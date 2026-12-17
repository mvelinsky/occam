export default defineNuxtConfig({
  compatibilityDate: '2026-12-17',
  devtools: { enabled: false },
  css: ['~/assets/css/main.css'],
  app: {
    head: {
      htmlAttrs: {
        lang: 'en',
      },
      title: 'OCCAM — Death to Claudish',
      meta: [
        { charset: 'utf-8' },
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        {
          name: 'description',
          content:
            'Syntax-tree prose, Typst, and UI microcopy linter. Every word on this page was written by an LLM at gunpoint.',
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
