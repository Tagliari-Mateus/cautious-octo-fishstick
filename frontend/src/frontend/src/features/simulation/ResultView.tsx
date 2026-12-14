import type { CompleteSimulationRequest, SimulationResponse } from '../../api/types'
import { Alert } from '../../components/Alert'
import { Tabs } from '../../components/Tabs'
import { formatNumber } from '../../lib/format'
import { FinancialView } from './FinancialView'
import { GenerationView } from './GenerationView'
import { InverterView } from './InverterView'
import { IrradianceView } from './IrradianceView'
import { MemorialTable } from './MemorialTable'
import { SensitivityPanel } from './SensitivityPanel'
import { SummaryCards } from './SummaryCards'
import { useReportDownload } from './useSimulation'

interface ResultViewProps {
  result: SimulationResponse
  request: CompleteSimulationRequest
}

/** Resultado da simulação: indicadores, avisos, memorial e detalhamentos por aba. */
export function ResultView({ result, request }: ResultViewProps) {
  const report = useReportDownload()

  return (
    <div className="result">
      <div className="result__header">
        <div>
          <h2>Resultado do pré-dimensionamento</h2>
          <p className="muted">
            {result.connection_type_label} · calculado em {formatNumber(result.elapsed_ms, 0)} ms ·
            memorial com {result.memorial.length} etapas
          </p>
        </div>
        <button
          type="button"
          className="button button--primary"
          onClick={() => report.download(request)}
          disabled={report.isPending}
        >
          {report.isPending ? 'Gerando PDF…' : 'Baixar memorial em PDF'}
        </button>
      </div>
      {report.error ? <Alert kind="error">{report.error}</Alert> : null}

      {result.warnings.length ? (
        <Alert kind="warning" title="Avisos">
          <ul className="list">
            {result.warnings.map((warning) => (
              <li key={warning}>{warning}</li>
            ))}
          </ul>
        </Alert>
      ) : null}

      <SummaryCards result={result} />

      <Tabs
        tabs={[
          {
            id: 'memorial',
            label: 'Memorial de cálculo',
            content: <MemorialTable steps={result.memorial} />,
          },
          { id: 'generation', label: 'Geração', content: <GenerationView result={result} /> },
          {
            id: 'irradiance',
            label: 'Irradiância',
            content: <IrradianceView irradiance={result.irradiance} />,
          },
          {
            id: 'inverter',
            label: 'Inversor',
            content: <InverterView selection={result.inverter} />,
          },
          {
            id: 'financial',
            label: 'Financeiro',
            content: <FinancialView financial={result.financial} />,
          },
          {
            id: 'sensitivity',
            label: 'Sensibilidade',
            content: <SensitivityPanel request={request} />,
          },
        ]}
      />
    </div>
  )
}
