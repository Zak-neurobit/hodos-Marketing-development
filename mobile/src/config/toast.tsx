import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import Icon from 'react-native-vector-icons/MaterialCommunityIcons';
import { BaseToast, ErrorToast, InfoToast } from 'react-native-toast-message';

const toastStyles = StyleSheet.create({
  base: {
    borderLeftWidth: 5,
    paddingHorizontal: 15,
    paddingVertical: 12,
    borderRadius: 8,
    marginHorizontal: 15,
    shadowColor: '#000',
    shadowOffset: {
      width: 0,
      height: 2,
    },
    shadowOpacity: 0.1,
    shadowRadius: 3.84,
    elevation: 5,
  },
  text1: {
    fontSize: 16,
    fontWeight: '600',
    color: '#212529',
  },
  text2: {
    fontSize: 14,
    color: '#6c757d',
    marginTop: 2,
  },
});

export const toastConfig = {
  success: (props: any) => (
    <BaseToast
      {...props}
      style={[toastStyles.base, { borderLeftColor: '#28a745' }]}
      contentContainerStyle={{ paddingHorizontal: 15 }}
      text1Style={toastStyles.text1}
      text2Style={toastStyles.text2}
      renderLeadingIcon={() => (
        <Icon
          name="check-circle"
          size={24}
          color="#28a745"
          style={{ marginLeft: 10 }}
        />
      )}
    />
  ),
  
  error: (props: any) => (
    <ErrorToast
      {...props}
      style={[toastStyles.base, { borderLeftColor: '#dc3545' }]}
      contentContainerStyle={{ paddingHorizontal: 15 }}
      text1Style={toastStyles.text1}
      text2Style={toastStyles.text2}
      renderLeadingIcon={() => (
        <Icon
          name="alert-circle"
          size={24}
          color="#dc3545"
          style={{ marginLeft: 10 }}
        />
      )}
    />
  ),
  
  info: (props: any) => (
    <InfoToast
      {...props}
      style={[toastStyles.base, { borderLeftColor: '#17a2b8' }]}
      contentContainerStyle={{ paddingHorizontal: 15 }}
      text1Style={toastStyles.text1}
      text2Style={toastStyles.text2}
      renderLeadingIcon={() => (
        <Icon
          name="information"
          size={24}
          color="#17a2b8"
          style={{ marginLeft: 10 }}
        />
      )}
    />
  ),
  
  warning: (props: any) => (
    <BaseToast
      {...props}
      style={[toastStyles.base, { borderLeftColor: '#ffc107' }]}
      contentContainerStyle={{ paddingHorizontal: 15 }}
      text1Style={toastStyles.text1}
      text2Style={toastStyles.text2}
      renderLeadingIcon={() => (
        <Icon
          name="alert"
          size={24}
          color="#ffc107"
          style={{ marginLeft: 10 }}
        />
      )}
    />
  ),
  
  custom: (props: any) => (
    <View style={[toastStyles.base, { borderLeftColor: '#007bff' }]}>
      <View style={{ flexDirection: 'row', alignItems: 'center' }}>
        {props.props?.icon && (
          <Icon
            name={props.props.icon}
            size={24}
            color="#007bff"
            style={{ marginRight: 10 }}
          />
        )}
        <View style={{ flex: 1 }}>
          <Text style={toastStyles.text1}>{props.text1}</Text>
          {props.text2 && <Text style={toastStyles.text2}>{props.text2}</Text>}
        </View>
      </View>
    </View>
  ),
};