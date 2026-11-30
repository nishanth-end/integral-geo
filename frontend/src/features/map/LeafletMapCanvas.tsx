import { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import type { ProjectFeatureProperties, ProjectGeoJSONFeature } from '../../types/project';
import styles from './LeafletMapCanvas.module.css';

interface LeafletMapCanvasProps {
  features: ProjectGeoJSONFeature[];
  selectedKey: string | null;
  onSelectFeature: (properties: ProjectFeatureProperties) => void;
}

const KARNATAKA_BOUNDS = L.latLngBounds(
  L.latLng(11.5, 74.0),
  L.latLng(18.5, 78.6)
);

export function LeafletMapCanvas({
  features,
  selectedKey,
  onSelectFeature,
}: LeafletMapCanvasProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const geoLayerRef = useRef<L.GeoJSON | null>(null);
  const onSelectRef = useRef(onSelectFeature);
  onSelectRef.current = onSelectFeature;

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      zoomControl: true,
      attributionControl: true,
    }).setView([14.5, 75.8], 7);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 18,
      attribution:
        '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);

    map.fitBounds(KARNATAKA_BOUNDS, { padding: [16, 16] });
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
      geoLayerRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    if (geoLayerRef.current) {
      geoLayerRef.current.remove();
      geoLayerRef.current = null;
    }

    const collection = {
      type: 'FeatureCollection' as const,
      features,
    };

    const layer = L.geoJSON(collection as GeoJSON.GeoJsonObject, {
      style: (feature) => {
        const key = feature?.properties?.project_key as string | undefined;
        const isSelected = Boolean(selectedKey && key === selectedKey);
        return {
          color: isSelected ? '#292821' : '#455b3a',
          weight: isSelected ? 6.5 : 4.2,
          opacity: isSelected ? 1 : 0.88,
          lineCap: 'round',
          lineJoin: 'round',
        };
      },
      pointToLayer: (feature, latlng) => {
        const key = feature?.properties?.project_key as string | undefined;
        const isSelected = Boolean(selectedKey && key === selectedKey);
        return L.circleMarker(latlng, {
          radius: isSelected ? 8 : 6,
          fillColor: isSelected ? '#a44b30' : '#455b3a',
          color: '#292821',
          weight: isSelected ? 2 : 1.5,
          opacity: 1,
          fillOpacity: 0.92,
        });
      },
      onEachFeature: (feature, featureLayer) => {
        const props = feature.properties as ProjectFeatureProperties | undefined;
        if (!props) return;
        featureLayer.bindTooltip(
          `${props.nh_number || 'NO-NH'} · ${props.corridor_name || 'Highway Section'}`,
          { sticky: true }
        );
        featureLayer.on('click', () => {
          onSelectRef.current(props);
        });
      },
    });

    layer.addTo(map);
    geoLayerRef.current = layer;
  }, [features, selectedKey]);

  return (
    <div className={styles.mapWrapper}>
      <div
        ref={containerRef}
        className={styles.mapCanvas}
        aria-label="Interactive Leaflet map of Karnataka NHAI highway projects"
      />
    </div>
  );
}
