import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { domAnimation, LazyMotion, MotionConfig } from 'framer-motion'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { HelmetProvider } from 'react-helmet-async'
import { RouterProvider } from 'react-router-dom'
import { router } from '@/app/router'
import '@/i18n'
import { captureUtm } from '@/lib/utm'
import { configureAssetBackgrounds } from '@/lib/assets'
import '@/styles/index.css'
import '@/styles/royal.css'
import '@/styles/reference.css'
import '@/styles/site.css'
import '@/styles/kent-v2.css'
import '@/styles/purchase-design.css'
import '@/styles/comfort.css'
import '@/styles/select.css'
import '@/styles/modal.css'
import '@/styles/typography.css'
import '@/styles/navbar.css'
import '@/styles/product-stage.css'
import '@/styles/premium-product-stage.css'
import '@/styles/glass-motion.css'
import '@/styles/mobile.css'
import '@/styles/approved-type-refinement.css'
import '@/styles/arabic-luxury-type.css'
import '@/styles/light-readability.css'
import '@/styles/personalization-preview.css'
import '@/styles/product-card-fill.css'
import '@/styles/product-studio-theme.css'
import '@/styles/storefront-canvas.css'
import '@/styles/storefront-product-cards.css'
import '@/styles/home-warm-reference.css'
import '@/styles/clean-product-photos.css'
import '@/styles/light-background.css'
import '@/styles/home-card-elevation.css'
import '@/styles/catalog-studio-background.css'
import '@/styles/catalog-card-info.css'
import '@/styles/light-wood-grain.css'
import '@/styles/home-performance.css'

captureUtm()
configureAssetBackgrounds()

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 5 * 60 * 1000, refetchOnWindowFocus: false, retry: 1 },
  },
})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <HelmetProvider>
      <QueryClientProvider client={queryClient}>
        <LazyMotion features={domAnimation} strict>
          <MotionConfig reducedMotion="always">
            <RouterProvider router={router} />
          </MotionConfig>
        </LazyMotion>
      </QueryClientProvider>
    </HelmetProvider>
  </StrictMode>,
)

// Colour transitions only after the first paint, so the initial theme never animates.
requestAnimationFrame(() => document.documentElement.classList.add('theme-ready'))
