import React, { useState } from 'react';
import {
  View,
  StyleSheet,
  ScrollView,
  KeyboardAvoidingView,
  Platform,
  Image,
} from 'react-native';
import {
  Text,
  TextInput,
  Button,
  Card,
  Chip,
  useTheme,
  RadioButton,
  ActivityIndicator,
  Surface,
  IconButton,
} from 'react-native-paper';
import { useNavigation } from '@react-navigation/native';
import { useMutation } from '@tanstack/react-query';
import Clipboard from '@react-native-clipboard/clipboard';

import { Header } from '@/components/common/Header';
import { aiService } from '@/services/ai';
import { showToast } from '@/utils/toast';

interface GenerationForm {
  productName: string;
  productDescription: string;
  targetAudience: string;
  platform: string;
  tone: string;
  keywords: string;
  specialOffer?: string;
}

export function AIContentGeneratorScreen() {
  const theme = useTheme();
  const navigation = useNavigation();
  const [form, setForm] = useState<GenerationForm>({
    productName: '',
    productDescription: '',
    targetAudience: '',
    platform: 'facebook',
    tone: 'professional',
    keywords: '',
  });
  const [generatedContent, setGeneratedContent] = useState<any>(null);

  const generateMutation = useMutation({
    mutationFn: aiService.generateContent,
    onSuccess: (data) => {
      setGeneratedContent(data);
      showToast.success('Content generated successfully!');
    },
    onError: (error: any) => {
      showToast.error(error.message || 'Failed to generate content');
    },
  });

  const handleGenerate = () => {
    if (!form.productName || !form.productDescription || !form.targetAudience) {
      showToast.error('Please fill in all required fields');
      return;
    }

    generateMutation.mutate({
      ...form,
      keywords: form.keywords.split(',').map(k => k.trim()).filter(Boolean),
    });
  };

  const copyToClipboard = (text: string) => {
    Clipboard.setString(text);
    showToast.success('Copied to clipboard!');
  };

  const platforms = [
    { label: 'Facebook', value: 'facebook', icon: 'facebook' },
    { label: 'Google', value: 'google', icon: 'google' },
    { label: 'TikTok', value: 'tiktok', icon: 'music-note' },
    { label: 'LinkedIn', value: 'linkedin', icon: 'linkedin' },
  ];

  const tones = [
    { label: 'Professional', value: 'professional' },
    { label: 'Casual', value: 'casual' },
    { label: 'Friendly', value: 'friendly' },
    { label: 'Urgent', value: 'urgent' },
    { label: 'Humorous', value: 'humorous' },
    { label: 'Inspirational', value: 'inspirational' },
  ];

  return (
    <View style={styles.container}>
      <Header title="AI Content Generator" />

      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
        style={styles.keyboardView}
      >
        <ScrollView
          contentContainerStyle={styles.scrollContent}
          showsVerticalScrollIndicator={false}
        >
          {!generatedContent ? (
            <Card style={styles.formCard}>
              <Card.Content>
                <Text variant="titleLarge" style={styles.sectionTitle}>
                  Generate AI Content
                </Text>

                <TextInput
                  label="Product/Service Name *"
                  value={form.productName}
                  onChangeText={(text) => setForm({ ...form, productName: text })}
                  style={styles.input}
                />

                <TextInput
                  label="Product Description *"
                  value={form.productDescription}
                  onChangeText={(text) => setForm({ ...form, productDescription: text })}
                  multiline
                  numberOfLines={3}
                  style={styles.input}
                />

                <TextInput
                  label="Target Audience *"
                  value={form.targetAudience}
                  onChangeText={(text) => setForm({ ...form, targetAudience: text })}
                  placeholder="e.g., Young professionals aged 25-35"
                  style={styles.input}
                />

                <Text variant="titleMedium" style={styles.subTitle}>
                  Platform
                </Text>
                <View style={styles.platformContainer}>
                  {platforms.map((platform) => (
                    <Chip
                      key={platform.value}
                      selected={form.platform === platform.value}
                      onPress={() => setForm({ ...form, platform: platform.value })}
                      style={styles.chip}
                      icon={platform.icon}
                    >
                      {platform.label}
                    </Chip>
                  ))}
                </View>

                <Text variant="titleMedium" style={styles.subTitle}>
                  Tone of Voice
                </Text>
                <RadioButton.Group
                  onValueChange={(value) => setForm({ ...form, tone: value })}
                  value={form.tone}
                >
                  <View style={styles.toneContainer}>
                    {tones.map((tone) => (
                      <View key={tone.value} style={styles.radioItem}>
                        <RadioButton value={tone.value} />
                        <Text>{tone.label}</Text>
                      </View>
                    ))}
                  </View>
                </RadioButton.Group>

                <TextInput
                  label="Keywords (comma-separated)"
                  value={form.keywords}
                  onChangeText={(text) => setForm({ ...form, keywords: text })}
                  placeholder="e.g., innovative, affordable, premium"
                  style={styles.input}
                />

                <TextInput
                  label="Special Offer (optional)"
                  value={form.specialOffer}
                  onChangeText={(text) => setForm({ ...form, specialOffer: text })}
                  placeholder="e.g., 20% off first purchase"
                  style={styles.input}
                />

                <Button
                  mode="contained"
                  onPress={handleGenerate}
                  loading={generateMutation.isPending}
                  style={styles.generateButton}
                  icon="magic-staff"
                >
                  Generate Content
                </Button>
              </Card.Content>
            </Card>
          ) : (
            <>
              <Card style={styles.resultCard}>
                <Card.Content>
                  <View style={styles.resultHeader}>
                    <Text variant="titleLarge">Generated Content</Text>
                    <IconButton
                      icon="close"
                      onPress={() => setGeneratedContent(null)}
                    />
                  </View>

                  {/* Headlines */}
                  <Surface style={styles.contentSection}>
                    <Text variant="titleMedium" style={styles.contentTitle}>
                      Headlines
                    </Text>
                    {generatedContent.headlines?.map((headline: string, index: number) => (
                      <View key={index} style={styles.contentItem}>
                        <Text style={styles.contentText}>{headline}</Text>
                        <IconButton
                          icon="content-copy"
                          size={20}
                          onPress={() => copyToClipboard(headline)}
                        />
                      </View>
                    ))}
                  </Surface>

                  {/* Body Copy */}
                  <Surface style={styles.contentSection}>
                    <Text variant="titleMedium" style={styles.contentTitle}>
                      Body Copy
                    </Text>
                    {generatedContent.bodyCopy?.map((copy: string, index: number) => (
                      <View key={index} style={styles.contentItem}>
                        <Text style={styles.contentText}>{copy}</Text>
                        <IconButton
                          icon="content-copy"
                          size={20}
                          onPress={() => copyToClipboard(copy)}
                        />
                      </View>
                    ))}
                  </Surface>

                  {/* Call to Action */}
                  <Surface style={styles.contentSection}>
                    <Text variant="titleMedium" style={styles.contentTitle}>
                      Call to Action
                    </Text>
                    {generatedContent.cta?.map((cta: string, index: number) => (
                      <View key={index} style={styles.contentItem}>
                        <Text style={styles.contentText}>{cta}</Text>
                        <IconButton
                          icon="content-copy"
                          size={20}
                          onPress={() => copyToClipboard(cta)}
                        />
                      </View>
                    ))}
                  </Surface>

                  {/* Generated Image */}
                  {generatedContent.imageUrl && (
                    <Surface style={styles.contentSection}>
                      <Text variant="titleMedium" style={styles.contentTitle}>
                        Generated Image
                      </Text>
                      <Image
                        source={{ uri: generatedContent.imageUrl }}
                        style={styles.generatedImage}
                        resizeMode="cover"
                      />
                    </Surface>
                  )}

                  <View style={styles.actionButtons}>
                    <Button
                      mode="outlined"
                      onPress={() => setGeneratedContent(null)}
                      style={styles.actionButton}
                    >
                      Generate New
                    </Button>
                    <Button
                      mode="contained"
                      onPress={() => {
                        navigation.navigate('CreateCampaign', {
                          content: generatedContent,
                        });
                      }}
                      style={styles.actionButton}
                    >
                      Use in Campaign
                    </Button>
                  </View>
                </Card.Content>
              </Card>
            </>
          )}
        </ScrollView>
      </KeyboardAvoidingView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  keyboardView: {
    flex: 1,
  },
  scrollContent: {
    padding: 16,
    paddingBottom: 100,
  },
  formCard: {
    borderRadius: 16,
  },
  sectionTitle: {
    marginBottom: 20,
    fontWeight: 'bold',
  },
  input: {
    marginBottom: 16,
    backgroundColor: 'transparent',
  },
  subTitle: {
    marginTop: 8,
    marginBottom: 12,
    fontWeight: '600',
  },
  platformContainer: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
    marginBottom: 20,
  },
  chip: {
    marginBottom: 4,
  },
  toneContainer: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    marginBottom: 20,
  },
  radioItem: {
    flexDirection: 'row',
    alignItems: 'center',
    width: '50%',
    paddingVertical: 4,
  },
  generateButton: {
    marginTop: 20,
    paddingVertical: 8,
  },
  resultCard: {
    borderRadius: 16,
  },
  resultHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 20,
  },
  contentSection: {
    padding: 16,
    borderRadius: 12,
    marginBottom: 16,
    elevation: 1,
  },
  contentTitle: {
    marginBottom: 12,
    fontWeight: '600',
    color: '#6366f1',
  },
  contentItem: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: 12,
  },
  contentText: {
    flex: 1,
    fontSize: 14,
    lineHeight: 20,
    color: '#374151',
  },
  generatedImage: {
    width: '100%',
    height: 200,
    borderRadius: 8,
    marginTop: 8,
  },
  actionButtons: {
    flexDirection: 'row',
    gap: 12,
    marginTop: 20,
  },
  actionButton: {
    flex: 1,
  },
});