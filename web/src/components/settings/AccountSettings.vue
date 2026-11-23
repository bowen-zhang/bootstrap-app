<template>
  <v-container>
    <v-row compact>
      <v-col cols="12" sm="6">
        <v-text-field
          v-model="model.firstName"
          label="First Name"
          variant="outlined"
          prepend-inner-icon="mdi-account"
          :rules="[requiredRule]"
          hide-details="auto"
          @change="notifyChange"
        />
      </v-col>
      <v-col cols="12" sm="6">
        <v-text-field
          v-model="model.lastName"
          label="Last Name"
          variant="outlined"
          prepend-inner-icon="mdi-account"
          :rules="[requiredRule]"
          hide-details="auto"
          @change="notifyChange"
        />
      </v-col>
    </v-row>
    <v-row compact>
      <v-col cols="12">
        <v-text-field
          v-model="model.email"
          label="Email"
          variant="outlined"
          prepend-inner-icon="mdi-email"
          type="email"
          :rules="[requiredRule]"
          hide-details="auto"
          @change="notifyChange"
        />
      </v-col>
    </v-row>
    <v-row compact>
      <v-col cols="12">
        <v-btn
          prepend-icon="mdi-lock"
          color="primary"
          variant="tonal"
          @click="showChangePassword = true"
        >
          Change Password
        </v-btn>        
      </v-col>
    </v-row>
    <v-row compact>
      <v-col cols="12">
      <v-text-field
        v-model="apiKey"
        label="API Key"
        variant="outlined"
        prepend-inner-icon="mdi-key"
        readonly
        append-inner-icon="mdi-content-copy"
        @click:append-inner="copyApiKey"
      >
        <template v-slot:append>
          <v-btn
            color="primary"
            variant="tonal"
            :loading="isRegeneratingApiKey"
            :disabled="isRegeneratingApiKey"
            @click="regenerateApiKey"
          >
            Regenerate
          </v-btn>
        </template>
      </v-text-field>
      </v-col>
    </v-row>

    <v-dialog v-model="showChangePassword" max-width="400" persistent>
      <v-card class="pa-6">
        <v-card-title class="text-h6 mb-4">Change Password</v-card-title>
        <v-form v-model="isPasswordValid">
          <v-text-field
            v-model="newPassword"
            label="New Password"
            variant="outlined"
            prepend-inner-icon="mdi-lock"
            type="password"
            :rules="[requiredRule]"
            autofocus
          />
          <v-text-field
            v-model="confirmPassword"
            label="Re-enter New Password"
            variant="outlined"
            prepend-inner-icon="mdi-lock"
            type="password"
            :rules="[requiredRule, confirmPasswordRule]"
            @keydown.enter="handleChangePassword"
          />
        </v-form>
        <v-card-actions>
          <v-btn variant="text" color="primary" @click="showChangePassword = false">
            Cancel
          </v-btn>
          <v-btn
            color="primary"
            variant="tonal"
            :disabled="!isPasswordValid"
            @click="handleChangePassword"
          >
            Save
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </v-container>
</template>

<script lang="ts" setup>
import { onMounted, ref } from 'vue'
import { getAccountService } from '@/libs/api'
import type { Account } from '@/libs/account_pb'

const { modelValue: model } = defineProps<{ modelValue: Account }>()
const emit = defineEmits(['update:modelValue'])

const requiredRule = (v: string | null | undefined) =>
  !!(v && String(v).trim()) || 'Required'

const confirmPasswordRule = (v: string | null | undefined) =>
  v === newPassword.value || 'Passwords do not match'

const apiKey = ref('')

const isRegeneratingApiKey = ref(false)

const showChangePassword = ref(false)
const newPassword = ref('')
const confirmPassword = ref('')
const isPasswordValid = ref(false)

onMounted(async () => {
  try {
    const response = await getAccountService().getApiKey({ refresh: false });
    apiKey.value = response.apiKey;
  } catch (error) {
    console.error('Failed to load API key', error);
  }
});

async function regenerateApiKey() {
  isRegeneratingApiKey.value = true;
  try {
    const response = await getAccountService().getApiKey({ refresh: true });
    apiKey.value = response.apiKey;
  } catch (error) {
    console.error('Failed to regenerate API key', error);
  } finally {
    isRegeneratingApiKey.value = false;
  }
}

function copyApiKey() {
  if (apiKey.value) {
    navigator.clipboard.writeText(apiKey.value);
  }
}

async function handleChangePassword() {
  model.password = newPassword.value;
  notifyChange();  
  showChangePassword.value = false;
  newPassword.value = '';
  confirmPassword.value = '';
}

function notifyChange() {
  emit('update:modelValue', model);
}
</script>
