import { getAccountService } from '@/libs/api'
import router from '@/router'
import { ref } from 'vue'
import { AccountSchema } from '@/libs/account_pb'
import type { Account } from '@/libs/account_pb'
import { toJson, fromJson } from "@bufbuild/protobuf";

export const currentUser = ref<Account | null>(null);

await refreshCurrentUser();

export async function loginAsGuest() {
    const response = await getAccountService().loginAsGuest({});
    if (!response.account) {
        throw new Error('Login as guest failed: no account returned');
    }

    setCurrentUser(response.account);
    await router.push({ name: 'home' });
}

export async function login(email: string, password: string) {
    const response = await getAccountService().login({
      email,
      password,
    });

    if (!response.account) {
      throw new Error('Login failed: no account returned');
    }

    setCurrentUser(response.account);
    await router.push({ name: 'home' });
}

export async function logout() {
  try {
    await getAccountService().logout({});
  } catch (error) {
    console.error('Logout failed', error);
  } finally {
    clearCurrentUser();
    await router.push('/login');
  }
}

export async function getCurrentUser(complete: boolean = false): Promise<Account> {
  const response = await getAccountService().getCurrentUser({ complete });
  if (!response.account) {
    throw new Error('Failed to refresh current user: no account returned');
  }
  return response.account;
}

export async function refreshCurrentUser() {
  try {
    const user = await getCurrentUser();
    setCurrentUser(user);
  } catch (error) {
    clearCurrentUser();
  }
}

// Internal functions

function loadCurrentUser(): Account | null {
  const raw = localStorage.getItem('currentUser');
  if (!raw)
    return null;

  try {
    const user = fromJson(AccountSchema, raw) as Account;
    return user;
  } catch (error) {
    console.error('Failed to parse current user from localStorage', error);
    return null;
  }
}

function setCurrentUser(user: Account): Account {
  currentUser.value = user;
  const json = toJson(AccountSchema, user);
  localStorage.setItem('currentUser', JSON.stringify(json));
  return user;
}

function clearCurrentUser() {
  currentUser.value = null;
  localStorage.removeItem('currentUser');
}

