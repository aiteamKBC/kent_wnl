import { useMutation } from '@tanstack/react-query'
import { Star } from 'lucide-react'
import { useState } from 'react'
import { apiPost, errorDetail, fieldErrors } from '@/lib/api'
import { useLang } from '@/lib/useLang'
import '@/styles/my-orders.css'

export function OrderReview({
  reference,
  token,
  name = '',
  reviewed = false,
}: {
  reference: string
  token: string
  name?: string
  reviewed?: boolean
}) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const [rating, setRating] = useState(0)
  const [author, setAuthor] = useState(name)
  const [comment, setComment] = useState('')
  const review = useMutation({
    mutationFn: () =>
      apiPost(
        'reviews/',
        {
          kind: 'ORDER',
          rating,
          author_name: author.trim(),
          comment: comment.trim(),
          order_reference: reference,
          order_token: token,
          consent_display: false,
        },
        lang,
      ),
  })
  if (reviewed || review.isSuccess)
    return (
      <section className="order-review" role="status">
        <h2>{tr('شكرًا لتقييمك', 'Thank you for your review')}</h2>
        <p>
          {tr(
            'رأيك وصل لفريق كنت ويساعدنا نحسّن تجربتك.',
            'Your feedback has reached the Kent team and helps us improve.',
          )}
        </p>
      </section>
    )
  return (
    <form
      className="order-review"
      onSubmit={(event) => {
        event.preventDefault()
        if (rating && author.trim() && !review.isPending) review.mutate()
      }}
    >
      <h2>{tr('وصل طلبك؟ رأيك يهمنا', 'How was your order?')}</h2>
      <p>
        {tr(
          'شاركنا تقييمك للمنتجات وتجربة التوصيل.',
          'Tell us about your products and delivery experience.',
        )}
      </p>
      <fieldset className="order-review-stars">
        <legend>{tr('تقييمك من ١ إلى ٥', 'Your rating from 1 to 5')}</legend>
        {[1, 2, 3, 4, 5].map((value) => (
          <button
            key={value}
            type="button"
            aria-label={tr(`${value} من ٥ نجوم`, `${value} out of 5 stars`)}
            aria-pressed={rating === value}
            onClick={() => setRating(value)}
            disabled={review.isPending}
          >
            <Star size={25} fill={value <= rating ? 'currentColor' : 'none'} />
          </button>
        ))}
      </fieldset>
      <label>
        {tr('اسمك', 'Your name')}
        <input
          required
          maxLength={120}
          value={author}
          onChange={(e) => setAuthor(e.target.value)}
          autoComplete="name"
          disabled={review.isPending}
        />
      </label>
      <label>
        {tr('تعليقك (اختياري)', 'Comment (optional)')}
        <textarea
          rows={3}
          maxLength={3000}
          value={comment}
          onChange={(e) => setComment(e.target.value)}
          disabled={review.isPending}
        />
      </label>
      {review.isError && (
        <p role="alert">
          {errorDetail(review.error) ??
            Object.values(fieldErrors(review.error))[0] ??
            tr('تعذّر إرسال التقييم. حاول مرة أخرى.', 'Unable to send your review. Please retry.')}
        </p>
      )}
      <button className="k-btn" disabled={!rating || !author.trim() || review.isPending}>
        {review.isPending ? tr('جارٍ الإرسال…', 'Sending…') : tr('إرسال التقييم', 'Send review')}
      </button>
    </form>
  )
}
