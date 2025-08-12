import React from 'react';
import { View, StyleSheet, StatusBar } from 'react-native';
import { Appbar, Badge, useTheme } from 'react-native-paper';
import { useNavigation } from '@react-navigation/native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useAppSelector } from '@/store';

interface HeaderProps {
  title: string;
  back?: boolean;
  actions?: Array<{
    icon: string;
    onPress: () => void;
    badge?: number;
  }>;
}

export function Header({ title, back, actions }: HeaderProps) {
  const theme = useTheme();
  const navigation = useNavigation();
  const insets = useSafeAreaInsets();
  const unreadCount = useAppSelector(state => state.notifications.unreadCount);

  return (
    <>
      <StatusBar
        barStyle="light-content"
        backgroundColor={theme.colors.primary}
      />
      <Appbar.Header
        style={[
          styles.header,
          {
            backgroundColor: theme.colors.primary,
            paddingTop: insets.top,
            height: 56 + insets.top,
          },
        ]}
      >
        {back && (
          <Appbar.BackAction
            onPress={() => navigation.goBack()}
            color="#fff"
          />
        )}
        
        <Appbar.Content
          title={title}
          titleStyle={styles.title}
        />
        
        {!back && (
          <View>
            <Appbar.Action
              icon="bell"
              onPress={() => navigation.navigate('Notifications' as never)}
              color="#fff"
            />
            {unreadCount > 0 && (
              <Badge
                size={18}
                style={styles.badge}
              >
                {unreadCount}
              </Badge>
            )}
          </View>
        )}
        
        {actions?.map((action, index) => (
          <View key={index}>
            <Appbar.Action
              icon={action.icon}
              onPress={action.onPress}
              color="#fff"
            />
            {action.badge && action.badge > 0 && (
              <Badge
                size={18}
                style={styles.badge}
              >
                {action.badge}
              </Badge>
            )}
          </View>
        ))}
      </Appbar.Header>
    </>
  );
}

const styles = StyleSheet.create({
  header: {
    elevation: 4,
    shadowOpacity: 0.1,
    shadowRadius: 4,
    shadowOffset: {
      width: 0,
      height: 2,
    },
  },
  title: {
    color: '#fff',
    fontSize: 20,
    fontWeight: '600',
  },
  badge: {
    position: 'absolute',
    top: 8,
    right: 8,
    backgroundColor: '#ef4444',
  },
});