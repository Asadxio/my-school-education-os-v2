/**
 * sw.js - Service Worker for My School Education OS
 * Handles offline caching, asset versioning, and push notification triggers.
 */

const CACHE_NAME = "myschool-cache-v1"
const OFFLINE_URL = "/offline"

const ASSETS_TO_CACHE = [
  "/offline",
  "/favicon.ico",
  "/manifest.json",
]

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      return cache.addAll(ASSETS_TO_CACHE)
    }).then(() => self.skipWaiting())
  )
})

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((cacheNames) => {
      return Promise.all(
        cacheNames.map((name) => {
          if (name !== CACHE_NAME) {
            console.log("[Service Worker] Clearing old cache:", name)
            return caches.delete(name)
          }
        })
      )
    }).then(() => self.clients.claim())
  )
})

// Intercept fetch requests
self.addEventListener("fetch", (event) => {
  // Only cache GET requests
  if (event.request.method !== "GET") return

  // Skip dynamic API calls
  if (event.request.url.includes("/api/v1/")) return

  event.respondWith(
    caches.match(event.request).then((cachedResponse) => {
      if (cachedResponse) {
        return cachedResponse
      }

      return fetch(event.request)
        .then((response) => {
          // If valid response, clone and cache it for static assets
          if (response && response.status === 200 && response.type === "basic") {
            const responseClone = response.clone()
            caches.open(CACHE_NAME).then((cache) => {
              cache.put(event.request, responseClone)
            })
          }
          return response
        })
        .catch(() => {
          // Fall back to offline page if request fails (e.g. offline html)
          if (event.request.mode === "navigate") {
            return caches.match(OFFLINE_URL)
          }
        })
    })
  )
})

// Push notifications receiver
self.addEventListener("push", (event) => {
  const data = event.data ? event.data.json() : { title: "Notification", body: "New update in My School OS!" }
  
  const options = {
    body: data.body,
    icon: "/icons/icon-192x192.png",
    badge: "/favicon.ico",
    data: {
      url: data.url || "/dashboard"
    }
  }

  event.waitUntil(
    self.registration.showNotification(data.title, options)
  )
})

// Notification click action
self.addEventListener("notificationclick", (event) => {
  event.notification.close()
  event.waitUntil(
    clients.openWindow(event.notification.data.url)
  )
})
