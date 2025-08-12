import { MD3LightTheme as DefaultTheme } from 'react-native-paper';
import { Theme } from 'react-native-paper/lib/typescript/types';

export const theme: Theme = {
  ...DefaultTheme,
  colors: {
    ...DefaultTheme.colors,
    primary: '#007bff',
    secondary: '#6c757d',
    tertiary: '#28a745',
    error: '#dc3545',
    warning: '#ffc107',
    info: '#17a2b8',
    success: '#28a745',
    
    // Custom colors
    background: '#f8f9fa',
    surface: '#ffffff',
    text: '#212529',
    onPrimary: '#ffffff',
    onSecondary: '#ffffff',
    onSurface: '#212529',
    onBackground: '#212529',
    
    // Extended palette
    primaryContainer: '#cfe2ff',
    secondaryContainer: '#e2e3e5',
    tertiaryContainer: '#d1e7dd',
    errorContainer: '#f8d7da',
    
    // Gradients (as arrays for LinearGradient)
    primaryGradient: ['#007bff', '#0056b3'],
    secondaryGradient: ['#6c757d', '#495057'],
    successGradient: ['#28a745', '#1e7e34'],
  },
  
  roundness: 8,
  
  fonts: {
    ...DefaultTheme.fonts,
    regular: {
      fontFamily: 'System',
      fontWeight: '400',
    },
    medium: {
      fontFamily: 'System',
      fontWeight: '500',
    },
    bold: {
      fontFamily: 'System',
      fontWeight: '700',
    },
    heavy: {
      fontFamily: 'System',
      fontWeight: '900',
    },
  },
};

// Dark theme variant
export const darkTheme: Theme = {
  ...theme,
  dark: true,
  colors: {
    ...theme.colors,
    primary: '#0d6efd',
    background: '#121212',
    surface: '#1e1e1e',
    text: '#ffffff',
    onPrimary: '#ffffff',
    onSecondary: '#ffffff',
    onSurface: '#ffffff',
    onBackground: '#ffffff',
    
    primaryContainer: '#084298',
    secondaryContainer: '#3d4144',
    tertiaryContainer: '#146c43',
    errorContainer: '#842029',
  },
};

// Spacing constants
export const spacing = {
  xs: 4,
  sm: 8,
  md: 16,
  lg: 24,
  xl: 32,
  xxl: 48,
};

// Common shadow styles
export const shadows = {
  small: {
    shadowColor: '#000',
    shadowOffset: {
      width: 0,
      height: 2,
    },
    shadowOpacity: 0.1,
    shadowRadius: 3.84,
    elevation: 2,
  },
  medium: {
    shadowColor: '#000',
    shadowOffset: {
      width: 0,
      height: 4,
    },
    shadowOpacity: 0.15,
    shadowRadius: 6.27,
    elevation: 5,
  },
  large: {
    shadowColor: '#000',
    shadowOffset: {
      width: 0,
      height: 6,
    },
    shadowOpacity: 0.2,
    shadowRadius: 9.11,
    elevation: 8,
  },
};