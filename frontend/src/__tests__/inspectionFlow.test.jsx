import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { vi } from 'vitest'

vi.mock('../services/api', () => ({
  api: {
    createInspection: vi.fn().mockResolvedValue({ inspection_id: 'INS-000099' }),
    runInspection: vi.fn().mockResolvedValue({
      inspection_id: 'INS-000099', width: 400, height: 400, mode: 'DEMO', model: 'MockDetector', model_version: 'demo-0',
      processing_ms: 120, severity_method: 'DEMO RULE-BASED', images: [],
      summary: { total_defects: 1, highest_severity: 'medium', average_confidence: 0.9, verdict: 'REVIEW' },
      xai: { explanation_type: 'DEMO / SIMULATED', explanation: 'Simulated.', heatmap_available: false },
      detections: [{ id: 1, class_name: 'scratches', display_name: 'Scratches', confidence: 0.91, severity: 'medium', area: 900, area_ratio: 0.01, bbox: { x1: 10, y1: 10, x2: 40, y2: 40 } }],
    }),
    enhance: vi.fn(), imageBlob: vi.fn().mockRejectedValue(new Error('no image')),
  },
}))
vi.mock('../context/ConfigContext', () => ({ useConfig: () => ({ config: { mode_label: 'DEMO', max_upload_mb: 10 } }) }))

import Inspection from '../pages/Inspection'
import { api } from '../services/api'

beforeAll(() => { URL.createObjectURL = vi.fn(() => 'blob:x'); URL.revokeObjectURL = vi.fn() })

test('upload -> inspect -> result shows defect, severity and DEMO label', async () => {
  render(<MemoryRouter><Inspection /></MemoryRouter>)
  const input = screen.getByLabelText('Choose image')
  await userEvent.upload(input, new File(['x'], 'steel.jpg', { type: 'image/jpeg' }))
  await userEvent.click(screen.getByRole('button', { name: /run inspection/i }))
  await waitFor(() => expect(api.runInspection).toHaveBeenCalled())
  expect(await screen.findByText('Scratches')).toBeInTheDocument()
  expect(screen.getByText(/DEMO \/ SIMULATED/)).toBeInTheDocument()
  expect(screen.getAllByText('Medium').length).toBeGreaterThan(0)
})

test('rejects unsupported file types with a clear message', async () => {
  render(<MemoryRouter><Inspection /></MemoryRouter>)
  const input = screen.getByLabelText('Choose image')
  await userEvent.upload(input, new File(['x'], 'notes.txt', { type: 'text/plain' }), { applyAccept: false })
  expect(await screen.findByRole('alert')).toHaveTextContent(/unsupported file type/i)
})
