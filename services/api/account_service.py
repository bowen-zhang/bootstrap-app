import copy
import datetime
import logging
import secrets

from connectrpc.code import Code
from connectrpc.errors import ConnectError
from connectrpc.request import RequestContext
from fastapi import HTTPException
from protobuf import wkt, Oneof
from protos import account_pb, api_connect, api_pb, storage_connect, storage_pb
from services.api import account_utils
from shared.common import metric_builder, settings
from third_party.bootstrap_utils import auth_utils as auth_utils


_ACCOUNT_SERVICE_FULLNAME = api_connect.AccountServiceASGIApplication.path.fget(None).lstrip("/")
_REFRESH_TOKEN_PATH = f"/api/{_ACCOUNT_SERVICE_FULLNAME}/RefreshToken"

_logger = logging.getLogger(__name__)


class AccountService(api_connect.AccountService):
    _guest_login = metric_builder.counter("guest_login")
    _user_signup = metric_builder.counter("user_signup")
    _user_login = metric_builder.counter("user_login")
    _user_total = metric_builder.gauge("user_total")
    _page_visit = metric_builder.counter("page_visit")

    _storage: storage_connect.StorageServiceClient
    _auth_writer: auth_utils.ServerAuthWriter

    def __init__(
            self,
            storage_service_client: storage_connect.StorageServiceClient,
            api_key_manager: account_utils.ApiKeyManager
        ):
        self._storage = storage_service_client
        self._api_key_manager = api_key_manager

        assert(settings.api_service_settings)
        assert(settings.api_service_settings.jwt_settings)
        jwt_settings = settings.api_service_settings.jwt_settings

        self._auth_writer = auth_utils.ServerAuthWriter(
            secret=jwt_settings.secret,
            algorithm=jwt_settings.algorithm,
            access_token_expiration_seconds=jwt_settings.access_token_expiration_seconds,
            refresh_token_expiration_seconds=jwt_settings.refresh_token_expiration_seconds,
            refresh_token_path=_REFRESH_TOKEN_PATH
        )
        self._guest_expiration = datetime.timedelta(seconds=jwt_settings.guest_account_expiration_seconds)

    async def login_as_guest(
        self, request: api_pb.LoginAsGuestRequest, ctx: RequestContext
    ) -> api_pb.LoginAsGuestResponse:
        account = account_pb.Account(
            type=account_pb.AccountType.GUEST,
            status=account_pb.AccountStatus.ACTIVE,
            email=f"guest-{secrets.token_hex(8)}@example.com",
            password=secrets.token_urlsafe(16),
            api_key=await self._api_key_manager.generate(),
            first_name="Guest",
            last_name="User",
            zipcode="98004",
            roles=[account_pb.Role.STUDENT],
            created_at = wkt.Timestamp().now(),
            created_from = account_utils.get_user_access_record(ctx),
            expire_by = wkt.Timestamp.from_datetime(datetime.datetime.now(tz=datetime.timezone.utc) + self._guest_expiration)
        )
        result = await self._storage.insert(storage_pb.InsertRequest(
            subject=Oneof("account", account)
        ))
        
        account.id = result.id
        _logger.warning(f"GUEST-ACCOUNT: id={account.id}, email={account.email}")

        # Update metrics
        self._guest_login.increment()

        self._grant(ctx, account)
        self._sanitize(account)
        return api_pb.LoginAsGuestResponse(account=account)

    async def signup(
        self, request: api_pb.SignupRequest, ctx: RequestContext
    ) -> api_pb.SignupResponse:
        email = request.email.strip()
        password = request.password
        first_name = request.first_name.strip()
        last_name = request.last_name.strip()

        if not email:
            raise Exception("Email cannot be empty")
        if not password:
            raise Exception("Password cannot be empty")

        current_account = await account_utils.get_account(self._storage, ctx)
        if current_account.type != account_pb.AccountType.GUEST:
            current_account = None
        existing_account = await self._find_by_email(email)

        account = account_pb.Account()
        if existing_account:
            # Try to reuse the account
            match existing_account.status:
                case account_pb.AccountStatus.ACTIVE:
                    raise Exception("Account with this email already exists")
                case account_pb.AccountStatus.SUSPENDED:
                    raise Exception("Account with this email is suspended")
                case account_pb.AccountStatus.DELETED:
                    # If the account was deleted, we can allow re-creation
                    pass
                case _:
                    raise Exception("Account with this email has an unknown status")

            account.id = existing_account.id
            account.created_at = copy.copy(existing_account.created_at)
            account.created_from = copy.copy(existing_account.created_from)
            if existing_account.api_key:
                self._api_key_manager.invalidate(existing_account.api_key)
            
        elif current_account:
            # Reuse the current guest account
            account.id = current_account.id
            account.created_at = copy.copy(current_account.created_at)
            account.created_from = copy.copy(current_account.created_from)
            if current_account.api_key:
                self._api_key_manager.invalidate(current_account.api_key)
        else:
            # Create a new account
            account.created_at = wkt.Timestamp().now()
            account.created_from = account_utils.get_user_access_record(ctx)

        account.type = account_pb.AccountType.USER
        account.status = account_pb.AccountStatus.ACTIVE
        account.email = email
        account.password = password
        account.api_key = await self._api_key_manager.generate()
        account.first_name = first_name
        account.last_name = last_name
        account.last_accessed_at = wkt.Timestamp().now()
        account.last_accessed_from = account_utils.get_user_access_record(ctx)
        account.expire_by = None
        account.deleted_at = None

        if account.id:
            await self._storage.update(storage_pb.UpdateRequest(
                subject=Oneof("account", account)
            ))
        else:
            result = await self._storage.insert(storage_pb.InsertRequest(
                subject=Oneof("account", account)
            ))
            account.id = result.id

        logdata = { 'id': account.id, 'email': account.email, 'zipcode': account.zipcode }
        if existing_account:
            _logger.warning("REACTIVATE-ACCOUNT", extra=logdata)
        elif current_account:
            _logger.warning("CONVERT-ACCOUNT", extra=logdata)
        else:
            _logger.warning("NEW-ACCOUNT", extra=logdata)

        # Update metrics
        self._user_signup.increment()
        result = await self._storage.count(storage_pb.CountRequest(
            subject_type=storage_pb.SubjectType.ACCOUNT
        ))
        self._user_total.update(result.count)

        self._grant(ctx, account)

        return api_pb.SignupResponse(account_id=account.id)

    async def update(
        self, request: api_pb.UpdateAccountRequest, ctx: RequestContext
    ) -> api_pb.UpdateAccountResponse:
        if not request.account:
            raise ConnectError(code=Code.INVALID_ARGUMENT, message="Account is required")
        
        account = await account_utils.get_account(self._storage, ctx)
        email = request.account.email.strip()

        if not email:
            raise Exception("Email cannot be empty")

        if account.email != email:
            exist_account = await self._find_by_email(email)
            if exist_account:
                raise HTTPException(status_code=400, detail="Email is already in use")

        account.email = email
        if request.account.password:
            account.password = request.account.password
        account.first_name = request.account.first_name.strip()
        account.last_name = request.account.last_name.strip()
        account.last_accessed_at = wkt.Timestamp().now()
        await self._storage.update(storage_pb.UpdateRequest(
            subject=Oneof("account", account)
        ))

        return api_pb.UpdateAccountResponse()

    async def login(
        self, request: api_pb.LoginRequest, ctx: RequestContext
    ) -> api_pb.LoginResponse:
        email = request.email.strip()
        password = request.password

        account = await self._find_by_email(email)
        if account is None:
            raise HTTPException(status_code=401, detail="Invalid email or password")
        if password != account.password:
            raise HTTPException(status_code=401, detail="Invalid email or password")
        if account.status != account_pb.AccountStatus.ACTIVE:
            raise HTTPException(status_code=403, detail="Account is not active")

        self._backfill(account)
        account.last_accessed_at = wkt.Timestamp().now()
        account.last_accessed_from = account_utils.get_user_access_record(ctx)
        await self._storage.update(storage_pb.UpdateRequest(
            subject=Oneof("account", account)
        ))

        self._user_login.increment()

        self._grant(ctx, account)

        self._sanitize(account)
        return api_pb.LoginResponse(account=account)

    async def get_current_user(
        self, request: api_pb.GetCurrentUserRequest, ctx: RequestContext
    ) -> api_pb.GetCurrentUserResponse:
        account = await account_utils.get_account(self._storage, ctx)

        self._backfill(account)
        account.last_accessed_at = wkt.Timestamp().now()
        account.last_accessed_from = account_utils.get_user_access_record(ctx)
        await self._storage.update(storage_pb.UpdateRequest(
            subject=Oneof("account", account)
        ))

        self._page_visit.increment()

        self._grant(ctx, account)

        self._sanitize(account, complete=request.complete)
        return api_pb.GetCurrentUserResponse(account=account)

    async def refresh_token(
        self, request: api_pb.RefreshTokenRequest, ctx: RequestContext
    ) -> api_pb.RefreshTokenResponse:
        account = await account_utils.get_account(self._storage, ctx)
        self._grant(ctx, account)
        return api_pb.RefreshTokenResponse()

    async def get_api_key(
        self, request: api_pb.GetApiKeyRequest, ctx: RequestContext
    ) -> api_pb.GetApiKeyResponse:
        account = await account_utils.get_account(self._storage, ctx)
        if not account.api_key or request.refresh:
            if account.api_key:
                self._api_key_manager.invalidate(account.api_key)
            account.api_key = await self._api_key_manager.generate()
            await self._storage.update(storage_pb.UpdateRequest(
                subject=Oneof("account", account)
            ))
        return api_pb.GetApiKeyResponse(
            api_key=account.api_key
        )

    async def logout(
        self, request: api_pb.LogoutRequest, ctx: RequestContext
    ) -> api_pb.LogoutResponse:
        self._auth_writer.reset(ctx)
        return api_pb.LogoutResponse()

    def _grant(self, ctx: RequestContext, account: account_pb.Account) -> None:
        self._auth_writer.grant(
            ctx=ctx,
            user_id=account.id, 
            expire_by=account.expire_by.to_datetime() if account.expire_by else None)

    async def _find_by_email(self, email: str) -> account_pb.Account | None:
        response = await self._storage.list(storage_pb.ListRequest(
            subject_type=storage_pb.SubjectType.ACCOUNT,
            filter=Oneof("account_filter", storage_pb.AccountFilter(email=email))
        ))
        if response.accounts:
            return response.accounts[0]
        return None

    def _sanitize(self, account: account_pb.Account, complete: bool = False) -> None:
        account.password = ""
        account.api_key = ""
        account.created_from = None
        account.last_accessed_from = None

    def _backfill(self, account: account_pb.Account) -> None:
        if not account.type:
            account.type = account_pb.AccountType.USER