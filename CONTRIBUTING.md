# Contributing to My School Education OS

Thank you for your interest in contributing to My School Education OS! We welcome all contributions that improve the quality, accessibility, and utility of this platform.

## 1. Code of Conduct

By participating, you agree to uphold our [Code of Conduct](CODE_OF_CONDUCT.md).

## 2. Getting Started

1. Fork the repository.
2. Clone your fork:
   ```bash
   git clone https://github.com/<your-username>/my-school-education-os.git
   ```
3. Create a branch for your feature or bug fix:
   ```bash
   git checkout -b feat/your-feature-name
   ```
4. Set up environment values by copying `.env.example` to `.env`.
5. Install dependencies and run tests:
   ```bash
   python -m pytest
   ```

## 3. Pull Request Guidelines

* Enforce clean code and architecture bounds (no circular domain dependencies).
* Ensure type checks, formatting, and unit tests pass cleanly.
* Document all interface changes.
