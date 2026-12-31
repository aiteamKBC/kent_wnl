import { useState, type FormEvent } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import { apiGet, apiPost, formErrorMessage } from '@/lib/api'
import { useLang } from '@/lib/useLang'
import type { OrderStatus } from '@/pages/OrderResultPage'
import type { ConsumerPolicy } from '@/lib/consumerPolicy'
import '@/styles/consumer-protection.css'

type ReturnInfo = {
  delivered_at: string | null
  return_until: string | null
  ordinary_expired: boolean
  policy: ConsumerPolicy
  policy_saved: boolean
  requests: { id: number; status: string; customer_message: string; quantity: number }[]
}
const labels: Record<string, [string, string]> = {
  NEW: ['طلب جديد', 'New'],
  REVIEW: ['قيد المراجعة', 'Under review'],
  COLLECTION: ['ترتيب الاستلام', 'Arranging collection'],
  EXCHANGED: ['تم الاستبدال', 'Exchanged'],
  REFUNDED: ['تم رد المبلغ', 'Refunded'],
  DECLINED: ['تم الرفض — راجع السبب', 'Declined — see reason'],
}
export function ReturnRequest({ order, token }: { order: OrderStatus; token: string }) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const path = `orders/${encodeURIComponent(order.reference)}/returns/`
  const info = useQuery({
    queryKey: ['order-returns', order.reference, token],
    queryFn: () =>
      apiGet<ReturnInfo>(`${path}?token=${encodeURIComponent(token)}`, lang, { cache: 'no-store' }),
    retry: false,
    refetchInterval: 60000,
  })
  const [reason, setReason] = useState('CHANGE_MIND')
  const [item, setItem] = useState(String(order.items[0]?.id ?? ''))
  const selected = order.items.find((i) => String(i.id) === item)
  const expired = Boolean(info.data?.ordinary_expired)
  const mutation = useMutation({
    mutationFn: (data: FormData) => apiPost(path, data, lang),
    onSuccess: () => {
      void info.refetch()
    },
  })
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    data.set('token', token)
    const photo = data.get('photo')
    if (photo instanceof File && !photo.size) data.delete('photo')
    mutation.mutate(data)
  }
  return (
    <section className="return-request">
      <details>
        <summary>{tr('طلب استبدال أو استرجاع', 'Request a return or exchange')}</summary>
        {info.isPending && (
          <p role="status">{tr('جارٍ تحميل بيانات الاستلام…', 'Loading delivery information…')}</p>
        )}
        {info.isError && (
          <p role="alert">
            <button type="button" onClick={() => void info.refetch()}>
              {tr('تعذّر التحميل — إعادة المحاولة', 'Unable to load — retry')}
            </button>
          </p>
        )}
        {info.data && (
          <>
            <p>
              {info.data.return_until
                ? `${tr('آخر موعد للإرجاع العادي:', 'Ordinary return deadline:')} ${new Date(info.data.return_until).toLocaleDateString(lang)}`
                : tr(
                    'تاريخ الاستلام قيد التأكيد؛ سنراجع المهلة معك ولن نحسبها من يوم الشراء.',
                    'Delivery date needs confirmation; the window is not calculated from purchase.',
                  )}
            </p>
            <form onSubmit={submit}>
              <label>
                {tr('القطعة', 'Item')}
                <select name="item" value={item} onChange={(e) => setItem(e.target.value)} required>
                  {order.items.map((i) => (
                    <option key={i.id} value={i.id}>
                      {i.name}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                {tr('الكمية', 'Quantity')}
                <input
                  key={item}
                  name="quantity"
                  type="number"
                  min="1"
                  max={selected?.qty ?? 1}
                  defaultValue="1"
                  required
                />
              </label>
              <label>
                {tr('نوع الطلب', 'Request')}
                <select name="kind">
                  <option value="RETURN">{tr('استرجاع', 'Return')}</option>
                  <option value="EXCHANGE">{tr('استبدال', 'Exchange')}</option>
                </select>
              </label>
              <label>
                {tr('السبب', 'Reason')}
                <select name="reason" value={reason} onChange={(e) => setReason(e.target.value)}>
                  <option value="CHANGE_MIND">{tr('تغيير الرأي', 'Change of mind')}</option>
                  <option value="DEFECT">{tr('عيب بالمنتج', 'Defective product')}</option>
                  <option value="WRONG_ITEM">{tr('غير مطابق للطلب', 'Not as ordered')}</option>
                  <option value="WARRANTY">{tr('طلب ضمان', 'Warranty claim')}</option>
                </select>
              </label>
              {expired && reason === 'CHANGE_MIND' && (
                <p role="alert">
                  {tr(
                    'انتهت مهلة تغيير الرأي. الإبلاغ عن عيب أو طلب ضمان ما زال متاحًا.',
                    'Ordinary returns have ended. Defect and warranty claims remain available.',
                  )}
                </p>
              )}
              {selected?.personalization?.line1 && (
                <p>
                  {tr(
                    'هذه قطعة مخصصة بالاسم؛ تغيير الرأي يخضع لاستثناء المنتجات المخصصة. العيب أو خطأ التنفيذ لا يسقط حقك.',
                    'This item is personalized; change-of-mind exclusions apply. Defect and production-error rights remain.',
                  )}
                </p>
              )}
              <label>
                {tr('اشرح طلبك', 'Describe your request')}
                <textarea name="description" minLength={5} maxLength={2000} required rows={3} />
              </label>
              <label>
                {tr('صورة للمشكلة (اختياري، حتى ٢ ميجابايت)', 'Photo (optional, up to 2 MB)')}
                <input name="photo" type="file" accept="image/jpeg,image/png,image/webp" />
              </label>
              <p>
                {tr(
                  'إرسال الطلب يسجّل طلب مراجعة، ولا يعني تنفيذ رد المبلغ فورًا.',
                  'Submitting requests a review; it does not issue an immediate refund.',
                )}
              </p>
              {mutation.isError && (
                <p role="alert">
                  {formErrorMessage(
                    mutation.error,
                    [],
                    tr('تعذّر الإرسال، حاول مرة أخرى.', 'Unable to submit; please retry.'),
                  )}
                </p>
              )}
              {mutation.isSuccess && (
                <p role="status">
                  {tr(
                    'تم تسجيل طلبك. تابع حالته بالأسفل.',
                    'Request received. Follow its status below.',
                  )}
                </p>
              )}
              <button
                className="k-btn k-btn-primary"
                disabled={mutation.isPending || (expired && reason === 'CHANGE_MIND')}
              >
                {mutation.isPending
                  ? tr('جارٍ الإرسال…', 'Sending…')
                  : tr('إرسال الطلب', 'Submit request')}
              </button>
            </form>
            <details>
              <summary>
                {info.data.policy_saved
                  ? tr('الشروط المسجلة مع طلب الشراء', 'Policy saved with this order')
                  : tr(
                      'السياسة الحالية — حقوق الطلب القديم محفوظة',
                      'Current policy — existing order rights remain',
                    )}
              </summary>
              <p style={{ whiteSpace: 'pre-line' }}>
                {lang === 'ar' ? info.data.policy.body_ar : info.data.policy.body_en}
              </p>
            </details>
          </>
        )}
      </details>
      {!!info.data?.requests.length && (
        <ul>
          {info.data.requests.map((r) => (
            <li key={r.id}>
              #{r.id} — {labels[r.status]?.[lang === 'ar' ? 0 : 1] ?? r.status}
              {r.customer_message && <p>{r.customer_message}</p>}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
