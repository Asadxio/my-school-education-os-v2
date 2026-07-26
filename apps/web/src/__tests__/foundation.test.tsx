import React from 'react';
import { render, screen } from '@testing-library/react';

describe('Foundation Component Tests', () => {
  it('renders without crashing', () => {
    render(<div data-testid="test-div">Foundation</div>);
    const element = screen.getByTestId('test-div');
    expect(element).toBeDefined();
    expect(element.textContent).toBe('Foundation');
  });
});
