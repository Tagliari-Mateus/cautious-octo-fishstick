import { useEffect, useRef } from 'react'

import { Alert } from './components/Alert'
import { ResultView } from './features/simulation/ResultView'
import { SimulationForm } from './features/simulation/SimulationForm'
import { useCatalog } from './features/simulation/useCatalog'
import { useSimulation } from './features/simulation/useSimulation'

const APP_VERSION = import.meta.env.VITE_APP_VERSION ?? '0.1.0'

export function App() {
  const catalog = useCatalog()
  const simulation = useSimulation()
  const resultRef = useRef<HTMLElement>(null)

  // Em telas estreitas o resultado fica abaixo do formulário: rola até ele ao concluir.
  useEffect(() => {
    if (simulation.result && window.matchMedia('(max-width: 960px)').matches) {
      resultRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }, [simulation.result])

  return (
    <>
      <header className="app-header">
        <div className="app-header__inner">
          <h1>Pré-dimensionamento fotovoltaico</h1>
          <p>
            Estimativa inicial de sistemas conectados à rede para unidades consumidoras do grupo B,
            com todas as premissas e etapas de cálculo expostas.
          </p>
        </div>
      </header>

      <main className="app-main">
        <section className="panel panel--form" aria-labelledby="form-title">
          <h2 id="form-title">Dados da unidade consumidora</h2>
          {catalog.status === 'loading' ? (
            <p className="muted" role="status">
              Carregando catálogos…
            </p>
          ) : catalog.status === 'error' ? (
            <Alert kind="error" title="Não foi possível carregar os catálogos">
              <p>{catalog.message}</p>
              <button type="button" className="button" onClick={catalog.reload}>
                Tentar novamente
              </button>
            </Alert>
          ) : (
            <SimulationForm
              catalog={catalog.catalog}
              isPending={simulation.isPending}
              onSubmit={simulation.run}
            />
          )}
        </section>

        <section className="panel panel--result" ref={resultRef} aria-live="polite">
          {simulation.error ? (
            <Alert kind="error" title="Não foi possível concluir a simulação">
              {simulation.error}
            </Alert>
          ) : null}
          {simulation.isPending ? (
            <p className="muted" role="status">
              Calculando…
            </p>
          ) : null}
          {simulation.result && simulation.request ? (
            <ResultView result={simulation.result} request={simulation.request} />
          ) : !simulation.error && !simulation.isPending ? (
            <div className="empty">
              <h2>Como funciona</h2>
              <ol className="list">
                <li>
                  Informe o histórico de consumo e o tipo de ligação (define o custo de
                  disponibilidade).
                </li>
                <li>
                  Indique a localização — a irradiância é obtida da NASA POWER — e a área útil.
                </li>
                <li>Escolha o módulo e a tarifa; ajuste as premissas se desejar.</li>
                <li>
                  Receba a configuração, o inversor compatível, a geração, o retorno e o memorial
                  completo.
                </li>
              </ol>
              <p className="muted">
                Use “Preencher com o estudo de caso do TCC” para ver um exemplo completo.
              </p>
            </div>
          ) : null}
        </section>
      </main>

      <footer className="app-footer">
        <p>
          Esta plataforma apoia o pré-dimensionamento e <strong>não substitui</strong> o projeto
          elétrico definitivo nem a avaliação de profissional habilitado. Versão {APP_VERSION}.
        </p>
      </footer>
    </>
  )
}
