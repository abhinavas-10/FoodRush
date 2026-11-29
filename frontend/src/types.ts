export type Restaurant = { id: number; name: string; slug: string; description: string; address: string; cuisine: string; image_url: string; rating: string; delivery_minutes: number; delivery_fee: string }
export type Page<T> = { count: number; next: string | null; previous: string | null; results: T[] }
