import React from 'react';
import { View, StyleSheet } from 'react-native';
import { ActivityIndicator, Text } from 'react-native-paper';
import LinearGradient from 'react-native-linear-gradient';
import LottieView from 'lottie-react-native';

export function LoadingScreen() {
  return (
    <LinearGradient
      colors={['#007bff', '#0056b3']}
      style={styles.container}
      start={{ x: 0, y: 0 }}
      end={{ x: 1, y: 1 }}
    >
      <View style={styles.content}>
        <View style={styles.logoContainer}>
          <Text style={styles.logoText}>HODOS</Text>
          <Text style={styles.tagline}>AI-Powered Marketing</Text>
        </View>
        
        <ActivityIndicator
          animating={true}
          color="#ffffff"
          size="large"
          style={styles.loader}
        />
      </View>
    </LinearGradient>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  content: {
    alignItems: 'center',
  },
  logoContainer: {
    marginBottom: 50,
    alignItems: 'center',
  },
  logoText: {
    fontSize: 48,
    fontWeight: 'bold',
    color: '#ffffff',
    letterSpacing: 4,
  },
  tagline: {
    fontSize: 16,
    color: '#ffffff',
    marginTop: 10,
    opacity: 0.9,
  },
  loader: {
    marginTop: 20,
  },
});