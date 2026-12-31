import { Link } from 'react-router-dom'
import { ShieldCheck } from 'lucide-react'
import { useConsumerPolicy } from '@/lib/consumerPolicy'
import { lp, useLang } from '@/lib/useLang'
import '@/styles/consumer-protection.css'

export function ConsumerProtection({ compact = false }: { compact?: boolean }) {
  const lang = useLang()
  const { data } = useConsumerPolicy()
  if (compact)
    return (
      <aside className="consumer-protection is-compact">
        <ShieldCheck size={20} aria-hidden="true" />
        <Link to={lp(lang, '/legal/consumer-protection')}>
          {lang === 'ar'
            ? `استبدال واسترجاع خلال ${data?.days ?? 15} يومًا — وفق الشروط`
            : `${data?.days ?? 15}-day returns and exchanges — terms apply`}
          {data?.inspection && (
            <span>
              {lang === 'ar'
                ? ' · معاينة وفق اتفاق الشحن'
                : ' · Inspection subject to shipping arrangements'}
            </span>
          )}
        </Link>
      </aside>
    )
  return (
    <aside
      className="consumer-protection"
      aria-label={lang === 'ar' ? 'حماية المستهلك' : 'Consumer protection'}
    >
      <ShieldCheck size={22} aria-hidden="true" />
      <div>
        <strong>
          {lang === 'ar'
            ? `استبدال واسترجاع خلال ${data?.days ?? 15} يومًا من الاستلام`
            : `Returns and exchanges within ${data?.days ?? 15} days of delivery`}
        </strong>
        <p>
          {lang === 'ar'
            ? 'وفق الشروط. احتفظ بالملصق والملحقات؛ حقوق العيوب والضمان محفوظة. للمنتجات المحفورة حسب الطلب شروط خاصة.'
            : 'Subject to terms. Retain labels and accessories; defect and warranty rights remain. Special terms apply to personalized items.'}
        </p>
        {data?.inspection && (
          <p>
            {lang === 'ar'
              ? 'معاينة قبل الاستلام وفق اتفاق شركة الشحن وتأكيد الطلب.'
              : 'Inspection before acceptance subject to carrier arrangements and order confirmation.'}
          </p>
        )}
        <Link to={lp(lang, '/legal/consumer-protection')}>
          {lang === 'ar' ? 'حماية المستهلك — اقرأ الشروط' : 'Consumer protection — read the terms'}
        </Link>
      </div>
    </aside>
  )
}
