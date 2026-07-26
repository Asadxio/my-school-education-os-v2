const nextJest = require('next/jest');

const createJestConfig = nextJest({
  dir: './',
});

const customJestConfig = {
  testEnvironment: 'jest-environment-jsdom',
  moduleNameMapper: {
    '^@/(.*)$': '<rootDir>/src/$1',
    '^@myschool/shared$': '<rootDir>/../../packages/shared/src',
  },
};

module.exports = createJestConfig(customJestConfig);
