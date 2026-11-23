import { ConnectError, Code, createClient, type Interceptor } from "@connectrpc/connect";
import { createGrpcWebTransport } from "@connectrpc/connect-web";
import { AccountService, GreetingService } from "../libs/api_pb";
import { logout } from "@/libs/user";

let refreshPromise: Promise<void> | null = null;

async function refreshAccessToken() {
  if (refreshPromise) {
    await refreshPromise;
    return;
  }

  console.log("Refreshing access token...");
  refreshPromise = getAccountService()
    .refreshToken({})
    .then(() => {
      console.log("Access token refreshed successfully");
    })
    .catch(async (error) => {
      console.log("Failed to refresh access token");
      throw error;
    })
    .finally(() => {
      refreshPromise = null;
    });

  await refreshPromise;
}

const refreshTokenMethod = `${AccountService.typeName}/RefreshToken`;
const grayList = new Set([
  `${AccountService.typeName}/GetCurrentUser`,
]);

const authInterceptor: Interceptor = (next) => async (req) => {
  const requestPath = `${req.service.typeName}/${req.method.name}`;
  console.log(`Request path: ${requestPath}`);

  try {
    return await next(req);
  } catch (error) {
    const connectErr = ConnectError.from(error);
    if (connectErr.code === Code.Unauthenticated) {
      if (requestPath === refreshTokenMethod) {
        console.log("Refresh token failed, logging out...");
        logout();
        throw error;
      }
      
      try {
        await refreshAccessToken();
      } catch (error) {
        console.log("Failed to refresh access token");
        if (!grayList.has(requestPath)) {
          logout();
        }
        throw error;
      }
      return await next(req);
    }

    throw error;
  }
};

const transport = createGrpcWebTransport({
  baseUrl: `${window.location.origin}/api`,
  useBinaryFormat: false,
  interceptors: [authInterceptor],
});

let greetingService: ReturnType<typeof createClient<typeof GreetingService>> | null = null;
let accountService: ReturnType<typeof createClient<typeof AccountService>> | null = null;

export function getGreetingService() {
  if (greetingService === null) {
    greetingService = createClient(GreetingService, transport);
  }
  return greetingService;
}

export function getAccountService() {
  if (accountService === null) {
    accountService = createClient(AccountService, transport);
  }
  return accountService;
}