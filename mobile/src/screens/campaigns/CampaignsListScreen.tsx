import React, { useState, useMemo } from 'react';
import {
  View,
  StyleSheet,
  FlatList,
  RefreshControl,
} from 'react-native';
import {
  Text,
  FAB,
  Searchbar,
  Chip,
  useTheme,
  Menu,
  IconButton,
  SegmentedButtons,
} from 'react-native-paper';
import { useNavigation } from '@react-navigation/native';
import { useQuery } from '@tanstack/react-query';

import { Header } from '@/components/common/Header';
import { CampaignCard } from '@/components/campaigns/CampaignCard';
import { EmptyState } from '@/components/common/EmptyState';
import { campaignsService } from '@/services/campaigns';
import { Campaign, CampaignStatus } from '@/types/campaign';

export function CampaignsListScreen() {
  const theme = useTheme();
  const navigation = useNavigation();
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<CampaignStatus | 'all'>('all');
  const [platformFilter, setPlatformFilter] = useState<string>('all');
  const [sortMenuVisible, setSortMenuVisible] = useState(false);
  const [sortBy, setSortBy] = useState<'date' | 'performance' | 'spend'>('date');

  const { data: campaigns, isLoading, refetch } = useQuery({
    queryKey: ['campaigns'],
    queryFn: campaignsService.getCampaigns,
  });

  const filteredCampaigns = useMemo(() => {
    if (!campaigns) return [];

    return campaigns.filter((campaign: Campaign) => {
      // Search filter
      if (searchQuery && !campaign.name.toLowerCase().includes(searchQuery.toLowerCase())) {
        return false;
      }

      // Status filter
      if (statusFilter !== 'all' && campaign.status !== statusFilter) {
        return false;
      }

      // Platform filter
      if (platformFilter !== 'all' && !campaign.platforms.includes(platformFilter)) {
        return false;
      }

      return true;
    }).sort((a: Campaign, b: Campaign) => {
      switch (sortBy) {
        case 'performance':
          return b.performance.ctr - a.performance.ctr;
        case 'spend':
          return b.performance.spend - a.performance.spend;
        default:
          return new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime();
      }
    });
  }, [campaigns, searchQuery, statusFilter, platformFilter, sortBy]);

  const renderCampaign = ({ item }: { item: Campaign }) => (
    <CampaignCard
      campaign={item}
      onPress={() => navigation.navigate('CampaignDetails', { id: item.id })}
    />
  );

  return (
    <View style={styles.container}>
      <Header
        title="Campaigns"
        rightAction={
          <Menu
            visible={sortMenuVisible}
            onDismiss={() => setSortMenuVisible(false)}
            anchor={
              <IconButton
                icon="sort"
                onPress={() => setSortMenuVisible(true)}
              />
            }
          >
            <Menu.Item
              onPress={() => {
                setSortBy('date');
                setSortMenuVisible(false);
              }}
              title="Sort by Date"
              leadingIcon={sortBy === 'date' ? 'check' : undefined}
            />
            <Menu.Item
              onPress={() => {
                setSortBy('performance');
                setSortMenuVisible(false);
              }}
              title="Sort by Performance"
              leadingIcon={sortBy === 'performance' ? 'check' : undefined}
            />
            <Menu.Item
              onPress={() => {
                setSortBy('spend');
                setSortMenuVisible(false);
              }}
              title="Sort by Spend"
              leadingIcon={sortBy === 'spend' ? 'check' : undefined}
            />
          </Menu>
        }
      />

      <View style={styles.filtersContainer}>
        <Searchbar
          placeholder="Search campaigns..."
          value={searchQuery}
          onChangeText={setSearchQuery}
          style={styles.searchBar}
        />

        <View style={styles.statusFilter}>
          <SegmentedButtons
            value={statusFilter}
            onValueChange={(value) => setStatusFilter(value as CampaignStatus | 'all')}
            buttons={[
              { value: 'all', label: 'All' },
              { value: 'active', label: 'Active' },
              { value: 'paused', label: 'Paused' },
              { value: 'draft', label: 'Draft' },
            ]}
            density="small"
          />
        </View>

        <View style={styles.platformFilter}>
          <Chip
            selected={platformFilter === 'all'}
            onPress={() => setPlatformFilter('all')}
            style={styles.chip}
          >
            All Platforms
          </Chip>
          <Chip
            selected={platformFilter === 'facebook'}
            onPress={() => setPlatformFilter('facebook')}
            style={styles.chip}
          >
            Facebook
          </Chip>
          <Chip
            selected={platformFilter === 'google'}
            onPress={() => setPlatformFilter('google')}
            style={styles.chip}
          >
            Google
          </Chip>
          <Chip
            selected={platformFilter === 'tiktok'}
            onPress={() => setPlatformFilter('tiktok')}
            style={styles.chip}
          >
            TikTok
          </Chip>
        </View>
      </View>

      <FlatList
        data={filteredCampaigns}
        renderItem={renderCampaign}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.listContent}
        refreshControl={
          <RefreshControl
            refreshing={isLoading}
            onRefresh={refetch}
            colors={[theme.colors.primary]}
          />
        }
        ListEmptyComponent={
          <EmptyState
            icon="bullhorn-outline"
            title="No campaigns found"
            description={
              searchQuery || statusFilter !== 'all' || platformFilter !== 'all'
                ? "Try adjusting your filters"
                : "Create your first campaign to get started"
            }
            action={
              searchQuery || statusFilter !== 'all' || platformFilter !== 'all'
                ? undefined
                : {
                    label: "Create Campaign",
                    onPress: () => navigation.navigate('CreateCampaign'),
                  }
            }
          />
        }
      />

      <FAB
        icon="plus"
        style={[styles.fab, { backgroundColor: theme.colors.primary }]}
        onPress={() => navigation.navigate('CreateCampaign')}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  filtersContainer: {
    backgroundColor: '#fff',
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#e5e5e5',
  },
  searchBar: {
    marginBottom: 12,
    elevation: 0,
    backgroundColor: '#f5f5f5',
  },
  statusFilter: {
    marginBottom: 12,
  },
  platformFilter: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  chip: {
    marginBottom: 4,
  },
  listContent: {
    padding: 16,
    paddingBottom: 100,
  },
  fab: {
    position: 'absolute',
    right: 16,
    bottom: 16,
  },
});