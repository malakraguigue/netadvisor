import { renderHook, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as api from '../api/anomalies.js'
import useNombreAnomalies from './useNombreAnomalies'

beforeEach(() => {
  vi.restoreAllMocks()
})

describe('Badge des anomalies actives du menu (US-26)', () => {
  it('lit le nombre dans l’API', async () => {
    vi.spyOn(api, 'nombreAnomaliesActives').mockResolvedValue({ nombre: 6 })
    const { result } = renderHook(() => useNombreAnomalies(true, '/tableau-de-bord'))
    await waitFor(() => expect(result.current).toBe(6))
  })

  it('relit le nombre en changeant de page', async () => {
    const lire = vi
      .spyOn(api, 'nombreAnomaliesActives')
      .mockResolvedValueOnce({ nombre: 6 })
      .mockResolvedValueOnce({ nombre: 4 })
    const { result, rerender } = renderHook(({ chemin }) => useNombreAnomalies(true, chemin), {
      initialProps: { chemin: '/import' },
    })
    await waitFor(() => expect(result.current).toBe(6))
    rerender({ chemin: '/anomalies' })
    await waitFor(() => expect(result.current).toBe(4))
    expect(lire).toHaveBeenCalledTimes(2)
  })

  it('n’appelle pas l’API pour un rôle sans accès aux anomalies', () => {
    const lire = vi.spyOn(api, 'nombreAnomaliesActives')
    const { result } = renderHook(() => useNombreAnomalies(false, '/administration'))
    expect(result.current).toBeNull()
    expect(lire).not.toHaveBeenCalled()
  })

  it('cache le badge si l’API ne répond pas', async () => {
    vi.spyOn(api, 'nombreAnomaliesActives').mockRejectedValue(new Error('Base injoignable'))
    const { result } = renderHook(() => useNombreAnomalies(true, '/import'))
    await waitFor(() => expect(api.nombreAnomaliesActives).toHaveBeenCalled())
    expect(result.current).toBeNull()
  })
})
