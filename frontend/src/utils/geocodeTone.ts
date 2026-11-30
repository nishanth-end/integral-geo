import type { StatusTone } from '../components/ui/StatusLabel';

export function getGeocodeTone(geocodeStatus: string | null | undefined): StatusTone {
  if (!geocodeStatus) return 'neutral';
  if (geocodeStatus === 'Mapped') return 'mapped';
  if (geocodeStatus.toLowerCase().includes('pre-2010')) return 'flagged';
  return 'unplaced';
}
