import '@testing-library/jest-dom/vitest'
import { afterEach } from 'vitest'
import { cleanup } from '@testing-library/react'

// Vide le DOM entre deux tests
afterEach(() => cleanup())
