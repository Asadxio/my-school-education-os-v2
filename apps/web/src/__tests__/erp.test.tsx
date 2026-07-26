import React from 'react';
import { render, screen } from '@testing-library/react';
import { GlobalSearch } from '../components/ui/GlobalSearch';

// Mock useRouter
jest.mock('next/navigation', () => ({
  useRouter() {
    return {
      push: jest.fn(),
    };
  },
}));

describe('Advanced ERP UI Unit Tests', () => {
  it('renders GlobalSearch modal when open', () => {
    render(<GlobalSearch isOpen={true} onClose={() => {}} />);
    expect(screen.getByPlaceholderText(/Type to search/i)).toBeDefined();
  });

  it('does not render GlobalSearch modal when closed', () => {
    const { container } = render(<GlobalSearch isOpen={false} onClose={() => {}} />);
    expect(container.firstChild).toBeNull();
  });
});
