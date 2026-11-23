<template>
  <v-container class="d-flex justify-center align-center" style="min-height: 70vh; width: 100%">
    <v-card class="pa-6 content-card" style="min-width: 80%;">
      <v-card-title>Create a Free Account</v-card-title>
      <v-form ref="form">
      <v-container>
        <v-row>
          <v-col cols="6">
            <v-text-field
              v-model="firstName"
              label="First Name"
              variant="outlined"
              prepend-inner-icon="mdi-account"
              :rules="requiredRules"
              hide-details="auto"
            />
          </v-col>
          <v-col cols="6">
            <v-text-field
              v-model="lastName"
              label="Last Name"
              variant="outlined"
              prepend-inner-icon="mdi-account"
              :rules="requiredRules"
              hide-details="auto"
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="email"
              label="Email"
              variant="outlined"
              prepend-inner-icon="mdi-email"
              type="email"
              :rules="emailRules"
              hide-details="auto"
            />
          </v-col>
        </v-row>
        <v-row>
          <v-col cols="12">
            <v-text-field
              v-model="password"
              label="Password"
              variant="outlined"
              prepend-inner-icon="mdi-lock"
              type="password"
              :rules="requiredRules"
              hide-details="auto"
              @keydown.enter="handleSignUp"
            />
          </v-col>
        </v-row>
      </v-container>
      </v-form>

      <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-4">
        {{ errorMessage }}
      </v-alert>

      <v-alert v-if="successMessage" type="success" variant="tonal" class="mb-4">
        {{ successMessage }}
      </v-alert>
      <v-card-actions class="d-flex flex-column">
        <v-btn
          class="px-10"
          color="primary"
          variant="elevated"
          size="large"
          :loading="isSubmitting"
          :disabled="form?.isValid !== true || isSubmitting"
          @click="handleSignUp"
        >
          Sign Up
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-container>
</template>

<script lang="ts" setup>
import { ref } from 'vue'
import type { ValidationRule } from 'vuetify'
import { getAccountService } from '@/libs/api'
import { login } from '@/libs/user'

const form = ref<InstanceType<typeof import('vuetify/components').VForm>>();
const firstName = ref('')
const lastName = ref('')
const email = ref('')
const password = ref('')

const requiredRules: ValidationRule[] = [
  (v: string) => (v ?? '').trim() !== '' || 'Required.'
];
const emailRules: ValidationRule[] = [
  ...requiredRules,
  (v: string) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v ?? '') || 'Invalid email.',
]
const errorMessage = ref('')
const successMessage = ref('')
const isSubmitting = ref(false)

async function handleSignUp() {
  const trimmedFirstName = firstName.value.trim()
  const trimmedLastName = lastName.value.trim()
  const trimmedEmail = email.value.trim()
  const trimmedPassword = password.value.trim()

  if (!trimmedFirstName || !trimmedLastName || !trimmedEmail || !trimmedPassword) {
    errorMessage.value = 'First name, last name, email, and password are required.'
    successMessage.value = ''
    return
  }

  try {
    isSubmitting.value = true
    errorMessage.value = ''

    await getAccountService().signup({
      firstName: trimmedFirstName,
      lastName: trimmedLastName,
      email: trimmedEmail,
      password: trimmedPassword,
    })

    await login(trimmedEmail, trimmedPassword);
  } catch (error) {
    successMessage.value = ''
    errorMessage.value = error instanceof Error ? error.message : 'Unable to create account.'
  } finally {
    isSubmitting.value = false
  }
}
</script>
