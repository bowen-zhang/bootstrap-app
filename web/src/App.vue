<template>
  <v-app>
    <v-app-bar class="app-bar" flat scroll-behavior="hide" scroll-threshold="160">
      <v-app-bar-title class="app-title">
        <router-link to="/" class="text-decoration-none text-reset">
          BOOTSTRAP APP
        </router-link>
      </v-app-bar-title>

      <v-spacer />

      <template v-if="currentUser">
        <v-btn class="hidden-sm-and-up mr-2" icon="mdi-account" @click="onSettings" />
        <v-btn class="hidden-xs" prepend-icon="mdi-account" @click="onSettings">Hi, {{ currentUser.firstName }}</v-btn>
        <v-btn icon="mdi-logout" @click="logout" />
      </template>

      <template v-else>
        <v-btn variant="text" to="/signup">Sign up</v-btn>
        <v-btn variant="text" to="/login">Login</v-btn>
      </template>
    </v-app-bar>

    <v-main class="h-screen">
      <router-view />
    </v-main>
  </v-app>
</template>

<script lang="ts" setup>
import router from '@/router';
import { AccountType } from '@/libs/account_pb';
import { currentUser, logout } from '@/libs/user'

function onSettings() {
  if (currentUser.value) {
    if (currentUser.value.type === AccountType.GUEST) {
      router.push({ name: 'signup' });
    } else {
      router.push({ name: 'settings' });
    }
  }
}

</script>
