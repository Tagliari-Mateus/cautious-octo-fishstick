/**
 * Apelidos para os tipos gerados a partir do OpenAPI do backend (`schema.d.ts`).
 *
 * Regenerar após alterar a API: `npm run gen:api` (ou `make gen-api` na raiz).
 */
import type { components } from './schema'

type Schemas = components['schemas']

export type ConnectionType = Schemas['ConnectionType']
export type IrradianceSource = Schemas['IrradianceSource']

export type SimulationRequest = Schemas['SimulationRequest']
export type PremisesIn = Schemas['PremisesIn']
/** Requisição montada pelo formulário: as premissas são sempre preenchidas. */
export type CompleteSimulationRequest = SimulationRequest & { premises: PremisesIn }
export type TariffOverrideIn = Schemas['TariffOverrideIn']

export type SimulationResponse = Schemas['SimulationResponse']
export type CalculationStep = Schemas['CalculationStepOut']
export type ConsumptionResult = Schemas['ConsumptionOut']
export type IrradianceResult = Schemas['IrradianceOut']
export type ArrayResult = Schemas['ArrayOut']
export type InverterSelection = Schemas['InverterSelectionOut']
export type CompatibilityCheck = Schemas['CompatibilityCheckOut']
export type GenerationResult = Schemas['GenerationOut']
export type FinancialResult = Schemas['FinancialOut']
export type CashFlow = Schemas['CashFlowOut']
export type PremisesResult = Schemas['PremisesOut']

export type PVModule = Schemas['PVModuleOut']
export type Inverter = Schemas['InverterOut']
export type Tariff = Schemas['TariffOut']
export type ConnectionTypeInfo = Schemas['ConnectionTypeOut']
export type HealthResponse = Schemas['HealthResponse']
