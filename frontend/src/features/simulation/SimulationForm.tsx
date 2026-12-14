import { useState, type FormEvent } from 'react'

import type { CompleteSimulationRequest } from '../../api/types'
import { Field } from '../../components/Field'
import { formatNumber } from '../../lib/format'
import { ConsumptionInputs } from './ConsumptionInputs'
import {
  createCaseStudyForm,
  createEmptyForm,
  toRequest,
  validateForm,
  type FormErrors,
  type SimulationForm as FormModel,
} from './formState'
import { LocationFields } from './LocationFields'
import { PremisesFields } from './PremisesFields'
import type { Catalog } from './useCatalog'

interface SimulationFormProps {
  catalog: Catalog
  isPending: boolean
  onSubmit: (request: CompleteSimulationRequest) => void
}

const DEFAULT_MODULE_ID = 'ref-mono-585'

function initialForm(catalog: Catalog): FormModel {
  const base = createEmptyForm()
  return {
    ...base,
    connectionType: catalog.connectionTypes[0]?.value ?? base.connectionType,
    moduleId:
      catalog.modules.find((module) => module.id === DEFAULT_MODULE_ID)?.id ??
      catalog.modules[0]?.id ??
      '',
    tariffId: catalog.tariffs[0]?.id ?? '',
  }
}

/** Formulário de entrada (RF01 e RF02) com validação local antes do envio. */
export function SimulationForm({ catalog, isPending, onSubmit }: SimulationFormProps) {
  const [form, setForm] = useState<FormModel>(() => initialForm(catalog))
  const [errors, setErrors] = useState<FormErrors>({})

  const connection = catalog.connectionTypes.find((item) => item.value === form.connectionType)
  const selectedTariff = catalog.tariffs.find((tariff) => tariff.id === form.tariffId)

  function update<K extends keyof FormModel>(key: K, value: FormModel[K]) {
    setForm((current) => ({ ...current, [key]: value }))
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const nextErrors = validateForm(form)
    setErrors(nextErrors)
    if (Object.keys(nextErrors).length === 0) {
      onSubmit(toRequest(form))
    } else {
      event.currentTarget
        .querySelector<HTMLElement>('[aria-invalid="true"], .field--invalid input')
        ?.focus()
    }
  }

  return (
    <form className="form" onSubmit={handleSubmit} noValidate>
      <div className="form__toolbar">
        <button
          type="button"
          className="button button--ghost"
          onClick={() => {
            setForm((current) => createCaseStudyForm(current))
            setErrors({})
          }}
        >
          Preencher com o estudo de caso do TCC
        </button>
        <button
          type="button"
          className="button button--ghost"
          onClick={() => {
            setForm(initialForm(catalog))
            setErrors({})
          }}
        >
          Limpar tudo
        </button>
      </div>

      <ConsumptionInputs
        values={form.consumption}
        availabilityCostKwh={connection?.availability_cost_kwh}
        error={errors.consumption}
        onChange={(values) => update('consumption', values)}
      />

      <fieldset className="fieldset">
        <legend>Instalação</legend>
        <Field
          id="connection-type"
          label="Tipo de ligação"
          hint={
            connection
              ? `Custo de disponibilidade: ${connection.availability_cost_kwh} kWh/mês (REN ANEEL 1.000/2021)`
              : undefined
          }
        >
          <select
            id="connection-type"
            value={form.connectionType}
            onChange={(event) =>
              update('connectionType', event.target.value as FormModel['connectionType'])
            }
          >
            {catalog.connectionTypes.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label} — {item.availability_cost_kwh} kWh
              </option>
            ))}
          </select>
        </Field>
        <LocationFields
          latitude={form.latitude}
          longitude={form.longitude}
          errors={{ latitude: errors.latitude, longitude: errors.longitude }}
          onChange={({ latitude, longitude }) =>
            setForm((current) => ({ ...current, latitude, longitude }))
          }
        />
        <Field
          id="available-area"
          label="Área útil disponível (m²)"
          hint="Superfície livre de sombreamento para os módulos"
          error={errors.availableArea}
        >
          <input
            id="available-area"
            type="number"
            inputMode="decimal"
            step="any"
            min={0}
            value={form.availableArea}
            onChange={(event) => update('availableArea', event.target.value)}
          />
        </Field>
      </fieldset>

      <fieldset className="fieldset">
        <legend>Equipamento e tarifa</legend>
        <Field id="module" label="Módulo fotovoltaico">
          <select
            id="module"
            value={form.moduleId}
            onChange={(event) => update('moduleId', event.target.value)}
          >
            {catalog.modules.map((module) => (
              <option key={module.id} value={module.id}>
                {module.manufacturer} {module.model} · {formatNumber(module.area_m2)} m²
              </option>
            ))}
          </select>
        </Field>

        <div className="radio-group" role="radiogroup" aria-label="Origem da tarifa">
          <label className="radio">
            <input
              type="radio"
              name="tariff-mode"
              value="catalog"
              checked={form.tariffMode === 'catalog'}
              onChange={() => update('tariffMode', 'catalog')}
            />
            Tarifa do catálogo
          </label>
          <label className="radio">
            <input
              type="radio"
              name="tariff-mode"
              value="manual"
              checked={form.tariffMode === 'manual'}
              onChange={() => update('tariffMode', 'manual')}
            />
            Informar da minha fatura
          </label>
        </div>

        {form.tariffMode === 'catalog' ? (
          <Field
            id="tariff"
            label="Distribuidora / tarifa"
            hint={
              selectedTariff
                ? `R$ ${formatNumber(selectedTariff.energy_tariff_brl_kwh, 4)}/kWh · Fio B R$ ${formatNumber(selectedTariff.tusd_fio_b_brl_kwh, 4)}/kWh · ${selectedTariff.source}`
                : undefined
            }
          >
            <select
              id="tariff"
              value={form.tariffId}
              onChange={(event) => update('tariffId', event.target.value)}
            >
              {catalog.tariffs.map((tariff) => (
                <option key={tariff.id} value={tariff.id}>
                  {tariff.distributor} ({tariff.state}, {tariff.subgroup})
                </option>
              ))}
            </select>
          </Field>
        ) : (
          <div className="field-row">
            <Field
              id="energy-tariff"
              label="Tarifa total (R$/kWh)"
              hint="Valor da fatura ÷ kWh consumidos"
              error={errors.energyTariff}
            >
              <input
                id="energy-tariff"
                type="number"
                inputMode="decimal"
                step="any"
                min={0}
                value={form.energyTariff}
                onChange={(event) => update('energyTariff', event.target.value)}
              />
            </Field>
            <Field
              id="tusd-fio-b"
              label="TUSD Fio B (R$/kWh)"
              hint="Componente tarifária da distribuidora"
              error={errors.tusdFioB}
            >
              <input
                id="tusd-fio-b"
                type="number"
                inputMode="decimal"
                step="any"
                min={0}
                value={form.tusdFioB}
                onChange={(event) => update('tusdFioB', event.target.value)}
              />
            </Field>
          </div>
        )}
      </fieldset>

      <PremisesFields
        premises={form.premises}
        errors={errors}
        onChange={(premises) => update('premises', premises)}
      />

      <div className="form__submit">
        <button type="submit" className="button button--primary" disabled={isPending}>
          {isPending ? 'Calculando…' : 'Simular dimensionamento'}
        </button>
        {Object.keys(errors).length > 0 ? (
          <span className="field__error" role="alert">
            Corrija os campos destacados.
          </span>
        ) : null}
      </div>
    </form>
  )
}
