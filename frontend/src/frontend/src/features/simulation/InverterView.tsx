import type { InverterSelection } from '../../api/types'
import { formatNumber } from '../../lib/format'

interface InverterViewProps {
  selection: InverterSelection
}

function Check({ ok }: { ok: boolean }) {
  return (
    <span
      className={ok ? 'check check--ok' : 'check check--bad'}
      aria-label={ok ? 'atende' : 'não atende'}
    >
      {ok ? '✓' : '✗'}
    </span>
  )
}

/** Inversor selecionado e o histórico de verificação de compatibilidade (RF08). */
export function InverterView({ selection }: InverterViewProps) {
  const inv = selection.inverter
  const cfg = selection.configuration
  return (
    <div className="stack">
      <dl className="specs">
        <div>
          <dt>Inversor selecionado</dt>
          <dd>
            {inv.manufacturer} {inv.model} · {formatNumber(inv.nominal_ac_power_w, 0)} W CA ·{' '}
            {inv.phases === 3 ? 'trifásico' : 'monofásico'} · {inv.mppt_count} MPPT
          </dd>
        </div>
        <div>
          <dt>Limites de entrada CC</dt>
          <dd>
            Vcc máx. {formatNumber(inv.max_dc_voltage_v, 0)} V · MPPT{' '}
            {formatNumber(inv.mppt_min_voltage_v, 0)}–{formatNumber(inv.mppt_max_voltage_v, 0)} V ·{' '}
            {formatNumber(inv.max_input_current_a, 1)} A por MPPT · Pcc máx.{' '}
            {formatNumber(inv.max_dc_power_w, 0)} W
          </dd>
        </div>
        <div>
          <dt>Arranjo adotado</dt>
          <dd>
            {cfg.modules_in_series} módulo(s) em série × {cfg.parallel_strings} string(s) · Voc a
            frio {formatNumber(cfg.voc_cold_v, 1)} V · Vmp a quente {formatNumber(cfg.vmp_hot_v, 1)}{' '}
            V (célula a {formatNumber(selection.max_cell_temperature_c, 1)} °C) · Isc{' '}
            {formatNumber(cfg.isc_per_mppt_a, 1)} A · FDI {formatNumber(selection.dc_ac_ratio)}
          </dd>
        </div>
      </dl>
      <div className="table-wrap">
        <table className="table table--compact">
          <caption>
            Inversores avaliados em ordem crescente de potência até o primeiro compatível
          </caption>
          <thead>
            <tr>
              <th scope="col">Inversor</th>
              <th scope="col" className="num">
                Ns × Np
              </th>
              <th scope="col">Fases</th>
              <th scope="col">Pcc</th>
              <th scope="col">FDI</th>
              <th scope="col">Voc</th>
              <th scope="col">MPPT</th>
              <th scope="col">Isc</th>
              <th scope="col">Resultado</th>
            </tr>
          </thead>
          <tbody>
            {selection.evaluations.map((item) => (
              <tr key={item.inverter_id} className={item.compatible ? 'row--ok' : undefined}>
                <td>{item.inverter_name}</td>
                <td className="num">
                  {item.configuration.modules_in_series} × {item.configuration.parallel_strings}
                </td>
                <td>
                  <Check ok={item.phase_ok} />
                </td>
                <td>
                  <Check ok={item.dc_power_ok} />
                </td>
                <td>
                  <Check ok={item.ratio_ok} />{' '}
                  <small className="muted">{formatNumber(item.dc_ac_ratio)}</small>
                </td>
                <td>
                  <Check ok={item.voc_ok} />
                </td>
                <td>
                  <Check ok={item.mppt_ok} />
                </td>
                <td>
                  <Check ok={item.current_ok} />
                </td>
                <td>{item.reason}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
