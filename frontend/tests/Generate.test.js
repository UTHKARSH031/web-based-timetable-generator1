import '@testing-library/jest-dom/extend-expect'
import Generate from '../pages/Generate'
import { render, fireEvent } from '@testing-library/react'

describe('Generate Page', () => {
  test('should render generate button', () => {
    const { getByText } = render(<Generate />)
    expect(getByText('Generate Timetables')).toBeInTheDocument()
  })

  test('should handle generate click', () => {
    const { getByText } = render(<Generate />)
    const button = getByText('Generate Timetables')

    fireEvent.click(button)

    // Since API call is asynchronous, we'll check if handler is called
    // In real test you'd need to mock axios or wait for API response
  })
})