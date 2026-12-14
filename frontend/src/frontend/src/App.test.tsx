import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { App } from './App'
import catalog from './test/fixtures/catalog.json'
import simulation from './test/fixtures/simulation.json'

const mocks = vi.hoisted(() => ({
  connectionTypes: vi.fn(),
  modules: vi.fn(),
  tariffs: vi.fn(),
  simulate: vi.fn(),
  simulateReport: vi.fn(),
}))

vi.mock('./api/client', async (importOriginal) => {
  const original = await importOriginal<typeof import('./api/client')>()
  return { ...original, api: { ...original.api, ...mocks } }
})

beforeEach(() => {
  vi.clearAllMocks()
  mocks.connectionTypes.mockResolvedValue(catalog.connectionTypes)
  mocks.modules.mockResolvedValue(catalog.modules)
  mocks.tariffs.mockResolvedValue(catalog.tariffs)
  mocks.simulate.mockResolvedValue(simulation)
})

describe('App', () => {
  it('carrega os catálogos e mostra as instruções iniciais', async () => {
    render(<App />)
    expect(await screen.findByLabelText('Tipo de ligação')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Como funciona' })).toBeInTheDocument()
    expect(screen.getByLabelText('Módulo fotovoltaico')).toHaveValue('ref-mono-585')
  })

  it('bloqueia o envio com o formulário vazio', async () => {
    const user = userEvent.setup()
    render(<App />)
    await screen.findByLabelText('Tipo de ligação')

    await user.click(screen.getByRole('button', { name: 'Simular dimensionamento' }))

    expect(screen.getByText('Informe ao menos um mês de consumo.')).toBeInTheDocument()
    expect(mocks.simulate).not.toHaveBeenCalled()
  })

  it('preenche o estudo de caso, simula e exibe o resultado com o memorial', async () => {
    const user = userEvent.setup()
    render(<App />)
    await screen.findByLabelText('Tipo de ligação')

    await user.click(screen.getByRole('button', { name: 'Preencher com o estudo de caso do TCC' }))
    expect(screen.getByLabelText('Mês 2')).toHaveValue(250)
    expect(screen.getByLabelText('Tipo de ligação')).toHaveValue('two_phase_three_wires')

    await user.click(screen.getByRole('button', { name: 'Simular dimensionamento' }))

    expect(mocks.simulate).toHaveBeenCalledTimes(1)
    const request = mocks.simulate.mock.calls[0]?.[0]
    expect(request.monthly_consumption_kwh).toHaveLength(12)
    expect(request.premises.performance_ratio).toBe(0.78)

    expect(
      await screen.findByRole('heading', { name: 'Resultado do pré-dimensionamento' }),
    ).toBeInTheDocument()
    expect(screen.getByText('4 × 585 Wp')).toBeInTheDocument()
    const installedCard = screen.getByText('Potência instalada').closest('.card')
    expect(installedCard).toHaveTextContent('2,34 kWp')

    const memorial = screen.getByRole('tabpanel')
    expect(within(memorial).getByText('Ef = Em − Ed')).toBeInTheDocument()
    expect(within(memorial).getByText('265,83 − 50')).toBeInTheDocument()

    await user.click(screen.getByRole('tab', { name: 'Inversor' }))
    expect(screen.getByRole('tabpanel')).toHaveTextContent('String 2 kW monofásico')
  })

  it('mostra o erro devolvido pela API', async () => {
    const user = userEvent.setup()
    const { ApiError } = await import('./api/client')
    mocks.simulate.mockRejectedValue(
      new ApiError('Nenhum inversor do catálogo é compatível.', 422, 'no_compatible_inverter'),
    )
    render(<App />)
    await screen.findByLabelText('Tipo de ligação')
    await user.click(screen.getByRole('button', { name: 'Preencher com o estudo de caso do TCC' }))
    await user.click(screen.getByRole('button', { name: 'Simular dimensionamento' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Nenhum inversor do catálogo é compatível.',
    )
  })
})
