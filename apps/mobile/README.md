# Expo Deployment

To deploy this application using EAS, you must set the `EXPO_TOKEN` environment variable. This allows EAS CLI to authenticate without manual login.

1. Generate an Access Token in your Expo account settings: https://expo.dev/settings/access-tokens
2. Export the token in your environment or CI/CD pipeline:
```bash
export EXPO_TOKEN="your-token-here"
```
3. Run the EAS build:
```bash
eas build -p android --profile production
eas build -p ios --profile production
```
