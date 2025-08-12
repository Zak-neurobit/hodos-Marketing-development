# HODOS Marketing Mobile App

## Overview

The HODOS Marketing mobile app is a React Native application that provides full access to the AI-powered marketing platform on iOS and Android devices.

## Features

### 1. Dashboard & Analytics
- Real-time campaign performance metrics
- Interactive charts and visualizations
- AI-powered insights and recommendations
- Quick actions for common tasks

### 2. Campaign Management
- Create and edit campaigns on the go
- Multi-platform campaign support
- Real-time status updates
- Budget and schedule management

### 3. AI Studio
- Content generation with GPT-4
- Image creation with DALL-E 3
- Video script generation
- AI-powered optimization suggestions

### 4. Security & Authentication
- Biometric authentication (Face ID/Touch ID)
- Multi-factor authentication (2FA/MFA)
- Secure token storage
- Session management

### 5. Notifications
- Push notifications for campaign alerts
- Real-time performance updates
- AI insights and recommendations
- Customizable notification preferences

## Technical Stack

- **Framework**: React Native 0.72.7
- **Navigation**: React Navigation 6
- **State Management**: Redux Toolkit + RTK Query
- **UI Components**: React Native Paper (Material Design)
- **Authentication**: JWT with secure storage
- **API Communication**: Axios with interceptors
- **Charts**: React Native Chart Kit
- **Animations**: Lottie React Native

## Project Structure

```
mobile/
├── src/
│   ├── components/       # Reusable UI components
│   ├── contexts/        # React contexts (Auth, Theme)
│   ├── navigation/      # Navigation configuration
│   ├── screens/         # Screen components
│   ├── services/        # API services
│   ├── store/          # Redux store and slices
│   ├── theme/          # Theme configuration
│   ├── types/          # TypeScript types
│   └── utils/          # Utility functions
├── ios/                # iOS specific code
├── android/            # Android specific code
├── __tests__/          # Test files
└── package.json        # Dependencies
```

## Setup Instructions

### Prerequisites
- Node.js 16+ and npm/yarn
- React Native development environment
- Xcode (for iOS)
- Android Studio (for Android)

### Installation

1. Install dependencies:
```bash
cd mobile
npm install
# or
yarn install
```

2. Install iOS pods:
```bash
cd ios && pod install
```

3. Configure environment:
```bash
cp .env.example .env
# Edit .env with your API URL
```

### Running the App

#### iOS
```bash
npm run ios
# or
yarn ios
```

#### Android
```bash
npm run android
# or
yarn android
```

### Building for Production

#### iOS
1. Open `ios/HodosMarketing.xcworkspace` in Xcode
2. Select "Any iOS Device" as target
3. Product → Archive
4. Follow App Store submission process

#### Android
```bash
cd android
./gradlew assembleRelease
# APK will be in android/app/build/outputs/apk/release/
```

For signed release:
```bash
./gradlew bundleRelease
# AAB will be in android/app/build/outputs/bundle/release/
```

## Key Features Implementation

### 1. Authentication Flow
- Secure token storage using Keychain (iOS) and Keystore (Android)
- Biometric authentication support
- Automatic token refresh
- MFA/2FA integration

### 2. Offline Support
- Redux persist for state persistence
- Optimistic updates
- Queue system for offline actions
- Automatic sync when online

### 3. Push Notifications
- Firebase Cloud Messaging integration
- Local notification scheduling
- Deep linking support
- Notification analytics

### 4. Performance Optimization
- React.memo for component optimization
- FlatList for large data sets
- Image caching with FastImage
- Code splitting with React.lazy

## API Integration

The app communicates with the backend API using:
- Axios for HTTP requests
- JWT authentication
- Request/response interceptors
- Automatic retry logic
- Error handling with user feedback

## Security Considerations

1. **Data Storage**
   - Sensitive data encrypted
   - No credentials in plain text
   - Secure keychain/keystore usage

2. **Network Security**
   - HTTPS only
   - Certificate pinning (optional)
   - API request signing

3. **Authentication**
   - JWT with short expiration
   - Refresh token rotation
   - Biometric authentication
   - MFA support

## Testing

### Unit Tests
```bash
npm test
```

### E2E Tests (Detox)
```bash
# iOS
npm run e2e:ios

# Android
npm run e2e:android
```

## Troubleshooting

### Common Issues

1. **Metro bundler issues**
   ```bash
   npx react-native start --reset-cache
   ```

2. **iOS build failures**
   ```bash
   cd ios && pod deintegrate && pod install
   ```

3. **Android build failures**
   ```bash
   cd android && ./gradlew clean
   ```

## Contributing

1. Fork the repository
2. Create feature branch
3. Commit changes
4. Push to branch
5. Create Pull Request

## License

This project is part of the HODOS Marketing Platform and follows the same license terms.