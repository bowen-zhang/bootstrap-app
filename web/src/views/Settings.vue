<template>
  <v-container class="fill-height">
    <v-card class="mx-auto pa-4" max-width="640">
      <v-card-title>Settings</v-card-title>

      <v-tabs v-model="tab" color="primary">
        <v-tab value="account">Account</v-tab>
        <v-tab value="preferences">Preferences</v-tab>
      </v-tabs>

      <v-tabs-window v-model="tab">
        <v-tabs-window-item value="account">
          <AccountSettings v-if="account" v-model="account" @update:modelValue="updateAccount" />
        </v-tabs-window-item>
        <v-tabs-window-item value="preferences">
          <PreferenceSettings />
        </v-tabs-window-item>
      </v-tabs-window>
    </v-card>

    <v-snackbar
      :model-value="!!errorMessage"
      color="error"
      :timeout="3000"
      @update:model-value="errorMessage = ''"
    >
      {{ errorMessage }}
    </v-snackbar>

    <v-snackbar
      :model-value="!!successMessage"
      color="success"
      :timeout="3000"
      @update:model-value="successMessage = ''"
    >
      {{ successMessage }}
    </v-snackbar>

  </v-container>
</template>

<script lang="ts" setup>
import { onMounted, ref } from 'vue'
import { clone } from '@bufbuild/protobuf'
import AccountSettings from '@/components/settings/AccountSettings.vue'
import PreferenceSettings from '@/components/settings/PreferenceSettings.vue'
import { getAccountService } from '@/libs/api'
import { refreshCurrentUser } from '@/libs/user'
import type { Account } from '@/libs/account_pb'
import { AccountSchema } from '@/libs/account_pb'

const tab = ref('account')
const account = ref<Account>()
const errorMessage = ref('')
const successMessage = ref('')

async function loadAccount() {
  try {
    const response = await getAccountService().getCurrentUser({ complete: true })
    if (!response.account) {
      throw new Error('No account data received.');
    }
    account.value = response.account
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'Failed to load account.';
  }
}

async function updateAccount(): Promise<boolean> {
  if (!account.value) {
    errorMessage.value = 'No account to update.';
    return false;
  }

  errorMessage.value = '';
  successMessage.value = '';
  try {
    await getAccountService().update({ account: account.value });
    account.value.password = ''
    await refreshCurrentUser();
    successMessage.value = 'Account updated successfully.';
    return true;
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'Failed to update account.';
    return false;
  } finally {
  }
}

onMounted(loadAccount)
</script>
