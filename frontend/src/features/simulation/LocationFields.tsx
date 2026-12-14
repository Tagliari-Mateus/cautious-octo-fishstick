import { useState } from 'react'

import { Field } from '../../components/Field'

interface LocationFieldsProps {
  latitude: string
  longitude: string
  errors: { latitude?: string; longitude?: string }
  onChange: (next: { latitude: string; longitude: string }) => void
}

/** Coordenadas do imóvel, com preenchimento pela geolocalização do navegador. */
export function LocationFields({ latitude, longitude, errors, onChange }: LocationFieldsProps) {
  const [geoStatus, setGeoStatus] = useState<'idle' | 'busy' | 'error'>('idle')
  const canGeolocate = typeof navigator !== 'undefined' && 'geolocation' in navigator

  function locate() {
    if (!canGeolocate) return
    setGeoStatus('busy')
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        onChange({ latitude: coords.latitude.toFixed(4), longitude: coords.longitude.toFixed(4) })
        setGeoStatus('idle')
      },
      () => setGeoStatus('error'),
      { timeout: 10_000 },
    )
  }

  return (
    <div className="location">
      <div className="field-row">
        <Field id="latitude" label="Latitude" error={errors.latitude} hint="Ex.: −25,52">
          <input
            id="latitude"
            type="number"
            inputMode="decimal"
            step="any"
            min={-90}
            max={90}
            value={latitude}
            onChange={(event) => onChange({ latitude: event.target.value, longitude })}
          />
        </Field>
        <Field id="longitude" label="Longitude" error={errors.longitude} hint="Ex.: −48,51">
          <input
            id="longitude"
            type="number"
            inputMode="decimal"
            step="any"
            min={-180}
            max={180}
            value={longitude}
            onChange={(event) => onChange({ latitude, longitude: event.target.value })}
          />
        </Field>
      </div>
      <div className="fieldset__actions">
        {canGeolocate ? (
          <button
            type="button"
            className="button button--ghost"
            onClick={locate}
            disabled={geoStatus === 'busy'}
          >
            {geoStatus === 'busy' ? 'Obtendo localização…' : 'Usar minha localização'}
          </button>
        ) : null}
        <span className="fieldset__summary">
          {geoStatus === 'error'
            ? 'Não foi possível obter a localização; informe as coordenadas manualmente.'
            : 'Dica: no Google Maps, clique com o botão direito no imóvel para copiar as coordenadas.'}
        </span>
      </div>
    </div>
  )
}
