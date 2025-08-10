# HODOS Marketing Mobile App

AI-Powered Marketing Platform for iOS and Android

## 🚀 Features

- **Real-time Dashboard** - Monitor campaign performance on the go
- **AI Content Generation** - Create compelling ads with AI assistance
- **Multi-Platform Management** - Control Facebook, Google, TikTok, LinkedIn campaigns
- **Push Notifications** - Instant alerts for important events
- **Biometric Authentication** - Secure access with Face ID/Touch ID
- **Offline Mode** - Access cached data without internet
- **Dark Mode** - Comfortable viewing in any lighting

## 🛠️ Tech Stack

- **Framework**: React Native 0.72
- **Language**: TypeScript
- **State Management**: Redux Toolkit
- **Data Fetching**: React Query
- **Navigation**: React Navigation 6
- **UI Library**: React Native Paper (Material Design)
- **Charts**: React Native Chart Kit
- **Authentication**: Keychain + AsyncStorage
- **Push Notifications**: Firebase Cloud Messaging

## 📋 Prerequisites

- Node.js 16+
- React Native CLI
- Xcode 14+ (for iOS)
- Android Studio (for Android)
- CocoaPods (for iOS)

## 🔧 Installation

1. Clone the repository:
```bash
cd mobile
```

2. Install dependencies:
```bash
npm install
# or
yarn install
```

3. Install iOS dependencies:
```bash
cd ios && pod install
cd ..
```

4. Configure environment:
```bash
cp .env.example .env
# Edit .env with your configuration
```

## 🏃‍♂️ Running the App

### iOS
```bash
npm run ios
# or for specific device
npm run ios -- --device "iPhone 14 Pro"
```

### Android
```bash
npm run android
# Make sure emulator is running or device is connected
```

### Metro Bundler
```bash
npm start
```

## 🏗️ Project Structure

```
mobile/
├── src/
│   ├── components/      # Reusable components
│   ├── screens/        # Screen components
│   ├── navigation/     # Navigation configuration
│   ├── services/       # API services
│   ├── store/          # Redux store
│   ├── hooks/          # Custom hooks
│   ├── utils/          # Utility functions
│   ├── types/          # TypeScript types
│   ├── theme/          # Theme configuration
│   └── assets/         # Images, fonts, etc.
├── ios/                # iOS native code
├── android/            # Android native code
└── __tests__/          # Test files
```

## 🔐 Security

- JWT token-based authentication
- Biometric authentication support
- Encrypted storage for sensitive data
- Certificate pinning for API calls
- Automatic session timeout

## 📱 Supported Platforms

### iOS
- iOS 13.0+
- iPhone 6s and newer
- iPad support

### Android
- Android 7.0 (API 24)+
- Minimum 2GB RAM
- ARM and x86 architectures

## 🧪 Testing

```bash
# Run unit tests
npm test

# Run e2e tests (Detox)
npm run e2e:ios
npm run e2e:android
```

## 📦 Building for Production

### iOS
```bash
cd ios
fastlane release
```

### Android
```bash
cd android
./gradlew assembleRelease
# or for AAB
./gradlew bundleRelease
```

## 🚀 Deployment

### iOS
1. Archive in Xcode
2. Upload to App Store Connect
3. Submit for review

### Android
1. Generate signed APK/AAB
2. Upload to Google Play Console
3. Submit for review

## 🐛 Debugging

```bash
# Open React Native Debugger
npm run debug

# View logs
npm run log:ios
npm run log:android
```

## 📊 Performance Optimization

- Image optimization with Fast Image
- List virtualization
- Memoization of expensive computations
- Lazy loading of screens
- Bundle size optimization

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📄 License

This project is licensed under the MIT License - see LICENSE file for details.

## 📞 Support

- Documentation: [docs.hodos.ai/mobile](https://docs.hodos.ai/mobile)
- Issues: [GitHub Issues](https://github.com/hodos/mobile/issues)
- Community: [community.hodos.ai](https://community.hodos.ai)
- Email: support@hodos.ai

## 🎯 Roadmap

- [ ] Apple Watch app
- [ ] Android Wear support
- [ ] Siri/Google Assistant integration
- [ ] AR ad preview
- [ ] Widget support
- [ ] Offline campaign creation

---

Built with ❤️ by the HODOS Team