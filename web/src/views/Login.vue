<template>
  <v-container class="d-flex justify-center align-center" style="min-height: 70vh;">
    <v-card width="420" class="pa-6">
      <v-card-title class="text-h5 mb-4">Login</v-card-title>

      <v-text-field
        v-model="email"
        label="Email"
        variant="outlined"
        prepend-inner-icon="mdi-email"
        type="email"
      />

      <v-text-field
        v-model="password"
        label="Password"
        variant="outlined"
        prepend-inner-icon="mdi-lock"
        type="password"
        @keydown.enter="handleLogin"
      />

      <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-4">
        {{ errorMessage }}
      </v-alert>

      <v-alert v-if="successMessage" type="success" variant="tonal" class="mb-4">
        {{ successMessage }}
      </v-alert>

      <v-btn
        color="primary"
        block
        size="large"
        :loading="isSubmitting"
        :disabled="isSubmitting"
        @click="handleLogin"
      >
        Login
      </v-btn>
    </v-card>
  </v-container>
</template>

<script lang="ts" setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { login } from '@/libs/user'

const email = ref('')
const password = ref('')
const errorMessage = ref('')
const successMessage = ref('')
const isSubmitting = ref(false)

async function handleLogin() {
  const trimmedEmail = email.value.trim()
  const trimmedPassword = password.value.trim()

  if (!trimmedEmail || !trimmedPassword) {
    errorMessage.value = 'Email and password are required.'
    successMessage.value = ''
    return
  }

  isSubmitting.value = true
  errorMessage.value = ''
  try {
    await login(trimmedEmail, trimmedPassword);
  } catch (error) {
    successMessage.value = ''
    errorMessage.value = `Unable to login: ${error instanceof Error ? error.message : 'unknown error.'}`
    console.error(errorMessage.value, error)
  } finally {
    isSubmitting.value = false
  }
}
</script>
