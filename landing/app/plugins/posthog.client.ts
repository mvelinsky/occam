import posthog from 'posthog-js'

export default defineNuxtPlugin(() => {
  const { posthogPublicKey, posthogHost } = useRuntimeConfig().public
  if (!posthogPublicKey) return

  const client = posthog.init(posthogPublicKey, {
    api_host: posthogHost || 'https://eu.i.posthog.com',
    defaults: '2025-11-30',
    person_profiles: 'identified_only',
    persistence: 'memory',
    capture_pageview: 'history_change',
    capture_pageleave: true,
    loaded: (ph) => {
      if (import.meta.dev) ph.debug()
    },
  })

  return {
    provide: {
      posthog: () => client,
    },
  }
})
