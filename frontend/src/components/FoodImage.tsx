import { useEffect, useState, type ImgHTMLAttributes } from 'react'
import { UtensilsCrossed } from 'lucide-react'
import { responsiveFoodImage } from '../lib/api'
import manifest from '../lib/demoImageManifest.json'

type FoodImageProps = Omit<ImgHTMLAttributes<HTMLImageElement>, 'src'> & {
  src?: string | null
  dishName?: string
  restaurantSlug?: string
  widthHint?: number
  previewWidth?: number
}

// Only substitute the development catalog's generic course art. Restaurant
// uploads and other menu photography always retain their original URL.
const editorialDishes: Record<string, string> = {
  'Paneer tikka': 'paneer-tikka',
  'Chicken tikka': 'chicken-tikka',
  'Tandoori mushroom': 'tandoori-mushroom',
  'Aloo chaat': 'aloo-chaat',
  'Butter chicken': 'butter-chicken',
  'Palak paneer': 'palak-paneer',
  'Chana masala': 'chana-masala',
  'Dal tadka': 'dal-tadka',
  'Chicken dumplings': 'dumplings',
  'Hakka noodles': 'noodles',
  'Chocolate panna cotta': 'dessert',
  'Classic smash burger': 'burger',
  'Margherita pizza': 'pizza',
  'Masala dosa': 'dosa',
  'Salmon maki': 'sushi',
}

const demoPhotoIds: Record<string, string> = {
  'Classic smash burger': '1568901346375-23c9450c58cd',
  'Margherita pizza': '1579751626657-72bc17010498',
  'Masala dosa': '1668236543090-82eba5ee5976',
}

export function editorialDishImage(src?: string | null, dishName?: string): string {
  const entry = (manifest.dishes as Record<string, { image: string; original: string }>)[dishName || '']
  if (entry && (!src || src === entry.original)) return entry.image
  const asset = dishName && editorialDishes[dishName]
  const seedId = dishName && demoPhotoIds[dishName]
  const isSeedPhoto = Boolean(seedId && src?.startsWith(`https://images.unsplash.com/photo-${seedId}?`))
  return asset && (!src || src.startsWith('/images/demo/') || isSeedPhoto)
    ? `/images/editorial/${asset}.jpg`
    : src || ''
}

export function demoRestaurantImage(src: string, slug: string): string {
  const entry = (manifest.restaurants as Record<string, { image: string; original: string }>)[slug]
  return entry && (!src || src === entry.original) ? entry.image : src
}

function foodSource(src: string, width: number) {
  if (/^\/images\/(editorial|dishes)\//.test(src) && width <= 320 && !src.endsWith('-preview.jpg')) {
    return src.replace(/\.jpg$/, '-preview.jpg')
  }
  if (src.startsWith('https://images.unsplash.com/')) {
    const url = new URL(src)
    url.searchParams.set('w', String(width))
    url.searchParams.set('auto', 'format')
    url.searchParams.set('fit', 'crop')
    url.searchParams.set('q', width <= 240 ? '70' : '82')
    return url.toString()
  }
  return responsiveFoodImage(src, width)
}

/** Food-specific image wrapper: Cloudinary gets responsive transforms; broken URLs fall back without layout shift. */
export default function FoodImage({ src, dishName, restaurantSlug, widthHint = 720, previewWidth, alt = '', className, ...props }: FoodImageProps) {
  const resolved = restaurantSlug ? demoRestaurantImage(src || '', restaurantSlug) : editorialDishImage(src, dishName)
  const full = resolved ? foodSource(resolved, widthHint) : ''
  const preview = previewWidth && resolved ? foodSource(resolved, previewWidth) : full
  const sourceKey = `${preview}\n${full}`
  const [status, setStatus] = useState({ key: sourceKey, fullReady: false, previewFailed: false, fullFailed: false })
  // A changed API image starts with fresh status in the same render. An error
  // from the previous dish cannot hide the next dish during a carousel turn.
  const current = status.key === sourceKey
    ? status
    : { key: sourceKey, fullReady: false, previewFailed: false, fullFailed: false }
  const visible = full === preview
    ? (current.fullFailed ? '' : full)
    : current.fullReady && !current.fullFailed
      ? full
      : !current.previewFailed ? preview : !current.fullFailed ? full : ''

  useEffect(() => {
    if (!full || full === preview) return
    const image = new Image()
    let active = true
    const update = (change: Partial<typeof current>) => {
      if (active) setStatus(previous => ({
        ...(previous.key === sourceKey ? previous : { key: sourceKey, fullReady: false, previewFailed: false, fullFailed: false }),
        ...change,
      }))
    }
    image.onload = () => {
      // Keep the preview until the full image is actually decoded.
      void image.decode().then(() => update({ fullReady: true })).catch(() => update({ fullFailed: true }))
    }
    image.onerror = () => update({ fullFailed: true })
    image.src = full
    return () => { active = false; image.onload = null; image.onerror = null }
  }, [full, preview, sourceKey])

  if (!visible) {
    return <span className={`food-image-fallback ${className || ''}`} role={alt ? 'img' : undefined} aria-label={alt || undefined} aria-hidden={!alt || undefined}>
      <UtensilsCrossed aria-hidden="true" size={22} />
    </span>
  }
  return <img {...props} key={sourceKey} className={className} src={visible} alt={alt} onError={() => {
    setStatus(previous => ({
      ...(previous.key === sourceKey ? previous : { key: sourceKey, fullReady: false, previewFailed: false, fullFailed: false }),
      previewFailed: previous.key === sourceKey ? previous.previewFailed || visible === preview : visible === preview,
      fullFailed: previous.key === sourceKey ? previous.fullFailed || visible === full : visible === full,
    }))
  }} />
}
