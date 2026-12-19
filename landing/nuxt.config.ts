export default defineNuxtConfig({
  compatibilityDate: '2026-12-17',
  ssr: false,
  devtools: { enabled: false },
  nitro: {
    preset: 'github_pages',
  },
  runtimeConfig: {
    public: {
      posthogPublicKey:
        process.env.NUXT_PUBLIC_POSTHOG_PUBLIC_KEY || 'phc_TvRQqYtWTqfzFIqI8nT8egjX3f6SyOCF1hyLvf42gpc',
      posthogHost: process.env.NUXT_PUBLIC_POSTHOG_HOST || 'https://us.i.posthog.com',
    },
  },
  css: ['~/assets/css/main.css'],
  app: {
    baseURL: process.env.NUXT_APP_BASE_URL || '/',
    head: {
      htmlAttrs: {
        lang: 'en',
      },
      title: 'OCCAM — Your personal bodyguard against AI-slop',
      meta: [
        { charset: 'utf-8' },
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        {
          name: 'description',
          content: 'Your personal bodyguard against AI-slop. 40 syntax-tree patterns for prose, Typst, and UI.',
        },
      ],
      link: [
        {
          rel: 'icon',
          type: 'image/svg+xml',
          href: "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20'%3E%3Crect width='20' height='20' fill='%230a0a0a'/%3E%3Cpath d='M4 16L16 4' stroke='%23f6f5f0' stroke-width='3.2' stroke-linecap='square'/%3E%3C/svg%3E",
        },
      ],
    },
  },
})
