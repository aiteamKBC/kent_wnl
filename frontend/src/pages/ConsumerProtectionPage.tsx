import { Link } from 'react-router-dom'
import { Helmet } from 'react-helmet-async'
import { BackButton } from '@/components/layout/BackButton'
import { useConsumerPolicy } from '@/lib/consumerPolicy'
import '@/styles/consumer-protection.css'
import { lp, useLang } from '@/lib/useLang'

export default function ConsumerProtectionPage() {
  const lang = useLang()
  const query = useConsumerPolicy()
  const title =
    lang === 'ar'
      ? 'حماية المستهلك والاستبدال والاسترجاع'
      : 'Consumer protection, exchanges and returns'
  return (
    <main className="container-k protection-page">
      <Helmet>
        <title>{title} | Kent</title>
      </Helmet>
      <BackButton />
      <h1>{title}</h1>
      {query.isPending && (
        <p role="status">{lang === 'ar' ? 'جارٍ تحميل الشروط…' : 'Loading policy…'}</p>
      )}
      {query.isError && (
        <p role="alert">
          <button onClick={() => void query.refetch()}>
            {lang === 'ar' ? 'تعذّر التحميل — إعادة المحاولة' : 'Unable to load — retry'}
          </button>
        </p>
      )}
      {query.data && (
        <>
          <h2>
            {lang === 'ar'
              ? `الإرجاع العادي خلال ${query.data.days} يومًا من الاستلام`
              : `Ordinary returns within ${query.data.days} days of delivery`}
          </h2>
          {(lang === 'ar' ? query.data.body_ar : query.data.body_en)
            .split('\n')
            .filter(Boolean)
            .map((text, i) => (
              <p key={i}>{text}</p>
            ))}
          {query.data.inspection && (
            <p>
              {lang === 'ar'
                ? 'المعاينة قبل الاستلام مفعّلة وفق اتفاق شركة الشحن وتأكيد طلبك.'
                : 'Inspection before acceptance is enabled subject to carrier arrangements and your order confirmation.'}
            </p>
          )}
        </>
      )}
      <p>
        {lang === 'ar'
          ? 'افتح تفاصيل طلبك ثم اختر «طلب استبدال أو استرجاع». لو رابط الطلب غير متاح، تواصل معنا برقم الطلب.'
          : 'Open your order details and choose “Request a return or exchange”. Contact us with the order reference if your link is unavailable.'}
      </p>
      <div className="protection-links">
        <Link className="k-btn k-btn-primary" to={lp(lang, '/orders')}>
          {lang === 'ar' ? 'طلباتي' : 'My orders'}
        </Link>
        <Link className="k-btn k-btn-outline" to={lp(lang, '/contact')}>
          {lang === 'ar' ? 'تواصل معنا' : 'Contact us'}
        </Link>
      </div>
    </main>
  )
}
