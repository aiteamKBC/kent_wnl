/* eslint-disable react-refresh/only-export-components -- route table module, not hot-refreshed */
import { createBrowserRouter, Navigate } from 'react-router-dom'
import { LangLayout } from '@/app/LangLayout'
import { preferredLang } from '@/lib/i18n-config'
import HomePage from '@/pages/KentHomePage'
import NotFoundPage from '@/pages/NotFoundPage'
import PlaceholderPage from '@/pages/PlaceholderPage'

const CollectionsPage = async () => ({ Component: (await import('@/pages/CollectionIndexPage')).default })
const CollectionDetailPage = async () => ({ Component: (await import('@/pages/CollectionEditorialPage')).default })
const ProductsPage = async () => ({ Component: (await import('@/pages/CatalogPage')).default })
const SetsPage = async () => ({ Component: (await import('@/pages/SetsPage')).default })
const OfficeSetupPage = async () => ({ Component: (await import('@/pages/OfficeSetupPage')).default })
const ProductDetailPage = async () => ({ Component: (await import('@/pages/ProductDetailPage')).default })
const PersonalizationPage = async () => ({ Component: (await import('@/pages/PersonalizationPage')).default })
const CorporatePage = async () => ({ Component: (await import('@/pages/CorporatePage')).default })
const AboutPage = async () => ({ Component: (await import('@/pages/AboutPage')).default })
const ContactPage = async () => ({ Component: (await import('@/pages/ContactPage')).default })
const CatalogueBookPage = async () => ({ Component: (await import('@/pages/CatalogueBookPage')).default })
const CartPage = async () => ({ Component: (await import('@/pages/CartPage')).default })
const CheckoutPage = async () => ({ Component: (await import('@/pages/CheckoutPage')).default })
const OrderResultPage = async () => ({ Component: (await import('@/pages/OrderResultPage')).default })
const MyOrdersPage = async () => ({ Component: (await import('@/pages/MyOrdersPage')).default })
const ShowroomPage = async () => ({ Component: (await import('@/pages/ShowroomPage')).default })
const CrystalPage = async () => ({ Component: (await import('@/pages/CrystalPage')).default })
const CrystalDetailPage = async () => ({ Component: (await import('@/pages/CrystalDetailPage')).default })

// Pages built in later phases (spec §14) render a placeholder so navigation never dead-ends.
const later = (path: string, titleKey: string) => ({
  path,
  element: <PlaceholderPage key={path} titleKey={titleKey} />,
})

// All public routes are prefixed with the language (spec §8).
export const router = createBrowserRouter([
  { path: '/', element: <Navigate to={`/${preferredLang()}`} replace /> },
  {
    path: '/:lang',
    element: <LangLayout />,
    children: [
      { index: true, element: <HomePage /> },
      { path: 'collections', lazy: CollectionsPage },
      { path: 'collections/:slug', lazy: CollectionDetailPage },
      { path: 'sets', lazy: SetsPage },
      { path: 'office-setup', lazy: OfficeSetupPage },
      { path: 'products', lazy: ProductsPage },
      { path: 'products/:slug', lazy: ProductDetailPage },
      { path: 'personalization', lazy: PersonalizationPage },
      { path: 'corporate', lazy: CorporatePage },
      { path: 'about', lazy: AboutPage },
      { path: 'contact', lazy: ContactPage },
      { path: 'catalogue', lazy: CatalogueBookPage },
      { path: 'showroom', lazy: ShowroomPage },
      { path: 'crystal', lazy: CrystalPage },
      { path: 'crystal/:slug', lazy: CrystalDetailPage },
      { path: 'cart', lazy: CartPage },
      { path: 'checkout', lazy: CheckoutPage },
      { path: 'checkout/result', lazy: OrderResultPage },
      { path: 'orders', lazy: MyOrdersPage },
      later('legal/privacy', 'footer.privacy'), // Phase 5
      { path: 'legal/consumer-protection', lazy: async () => ({ Component: (await import('@/pages/ConsumerProtectionPage')).default }) },
      { path: 'legal/shipping-returns', lazy: async () => ({ Component: (await import('@/pages/ConsumerProtectionPage')).default }) },
      later('legal/terms', 'footer.terms'), // Phase 5
      { path: '*', element: <NotFoundPage /> },
    ],
  },
])
