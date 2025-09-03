"use client";

import { useState, useEffect, useMemo } from "react";
import Link from "next/link";
import {
  Search,
  Filter,
  Grid,
  List,
  MoreHorizontal,
  TrendingUp,
  TrendingDown,
  AlertTriangle,
  CheckCircle,
  Building,
  Users,
  DollarSign,
  Calendar,
  MapPin,
  Phone,
  Mail,
  ExternalLink,
  Edit,
  Archive,
} from "lucide-react";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import type {
  LawFirm,
  FirmFilters,
  PracticeArea,
  FirmSize,
  ClientHealthStatus,
} from "@/types";

// Extended mock data for comprehensive law firm management
const mockLawFirms: LawFirm[] = [
  {
    id: "1",
    name: "Smith & Associates",
    legal_name: "Smith & Associates Law Firm LLC",
    size: "medium",
    practice_areas: ["personal_injury", "workers_compensation"],
    phone: "(555) 123-4567",
    email: "contact@smithlaw.com",
    website: "https://smithlaw.com",
    subscription_tier: "premium",
    marketing_budget: 25000,
    is_active: true,
    created_at: "2024-01-15T10:30:00Z",
    updated_at: "2024-02-28T14:22:00Z",
    health_status: "excellent",
    monthly_revenue: 125000,
    roi: 5.2,
    active_matters: 42,
    total_matters: 156,
    health_score: 94,
    locations: [
      {
        id: "1",
        firm_id: "1",
        name: "Main Office",
        is_primary: true,
        address_line1: "123 Legal Street",
        city: "New York",
        state: "NY",
        postal_code: "10001",
        country: "United States",
        phone: "(555) 123-4567",
        is_active: true,
      },
    ],
  },
  {
    id: "2",
    name: "Johnson Legal Group",
    legal_name: "Johnson Legal Group PC",
    size: "large",
    practice_areas: ["family_law", "estate_planning", "real_estate"],
    phone: "(555) 234-5678",
    email: "info@johnsonlegal.com",
    website: "https://johnsonlegal.com",
    subscription_tier: "enterprise",
    marketing_budget: 45000,
    is_active: true,
    created_at: "2023-11-20T09:15:00Z",
    updated_at: "2024-02-27T16:45:00Z",
    health_status: "good",
    monthly_revenue: 89000,
    roi: 3.8,
    active_matters: 67,
    total_matters: 289,
    health_score: 82,
    locations: [
      {
        id: "2",
        firm_id: "2",
        name: "Downtown Office",
        is_primary: true,
        address_line1: "456 Business Ave",
        city: "Los Angeles",
        state: "CA",
        postal_code: "90210",
        country: "United States",
        phone: "(555) 234-5678",
        is_active: true,
      },
    ],
  },
  {
    id: "3",
    name: "Davis Criminal Defense",
    legal_name: "Davis Criminal Defense Law Office",
    size: "small",
    practice_areas: ["criminal_defense"],
    phone: "(555) 345-6789",
    email: "lawyer@daviscriminal.com",
    subscription_tier: "basic",
    marketing_budget: 8000,
    is_active: true,
    created_at: "2024-02-01T08:45:00Z",
    updated_at: "2024-02-28T12:30:00Z",
    health_status: "at_risk",
    monthly_revenue: 34000,
    roi: 2.1,
    active_matters: 18,
    total_matters: 45,
    health_score: 65,
    locations: [
      {
        id: "3",
        firm_id: "3",
        name: "Main Office",
        is_primary: true,
        address_line1: "789 Court Street",
        city: "Chicago",
        state: "IL",
        postal_code: "60601",
        country: "United States",
        phone: "(555) 345-6789",
        is_active: true,
      },
    ],
  },
  {
    id: "4",
    name: "Williams & Partners",
    legal_name: "Williams & Partners LLP",
    size: "enterprise",
    practice_areas: ["corporate", "intellectual_property", "litigation"],
    phone: "(555) 456-7890",
    email: "contact@williamspartners.com",
    website: "https://williamspartners.com",
    subscription_tier: "enterprise",
    marketing_budget: 75000,
    is_active: true,
    created_at: "2023-08-10T14:20:00Z",
    updated_at: "2024-02-28T09:15:00Z",
    health_status: "excellent",
    monthly_revenue: 245000,
    roi: 6.1,
    active_matters: 123,
    total_matters: 456,
    health_score: 97,
    locations: [
      {
        id: "4",
        firm_id: "4",
        name: "Corporate Headquarters",
        is_primary: true,
        address_line1: "100 Corporate Plaza",
        city: "San Francisco",
        state: "CA",
        postal_code: "94105",
        country: "United States",
        phone: "(555) 456-7890",
        is_active: true,
      },
    ],
  },
  {
    id: "5",
    name: "Brown Immigration Law",
    legal_name: "Brown Immigration Law Firm",
    size: "small",
    practice_areas: ["immigration"],
    phone: "(555) 567-8901",
    email: "help@brownimmigration.com",
    subscription_tier: "premium",
    marketing_budget: 15000,
    is_active: true,
    created_at: "2023-12-05T11:30:00Z",
    updated_at: "2024-02-25T13:45:00Z",
    health_status: "good",
    monthly_revenue: 67000,
    roi: 4.3,
    active_matters: 89,
    total_matters: 234,
    health_score: 88,
    locations: [
      {
        id: "5",
        firm_id: "5",
        name: "Main Office",
        is_primary: true,
        address_line1: "234 Immigration Blvd",
        city: "Miami",
        state: "FL",
        postal_code: "33101",
        country: "United States",
        phone: "(555) 567-8901",
        is_active: true,
      },
    ],
  },
  {
    id: "6",
    name: "Miller Medical Malpractice",
    legal_name: "Miller Medical Malpractice Attorneys LLC",
    size: "medium",
    practice_areas: ["medical_malpractice", "personal_injury"],
    phone: "(555) 678-9012",
    email: "cases@millermedmal.com",
    website: "https://millermedmal.com",
    subscription_tier: "premium",
    marketing_budget: 35000,
    is_active: false,
    created_at: "2023-09-15T16:00:00Z",
    updated_at: "2024-01-20T10:15:00Z",
    health_status: "churned",
    monthly_revenue: 0,
    roi: 0,
    active_matters: 0,
    total_matters: 67,
    health_score: 25,
    locations: [
      {
        id: "6",
        firm_id: "6",
        name: "Main Office",
        is_primary: true,
        address_line1: "345 Medical Plaza",
        city: "Houston",
        state: "TX",
        postal_code: "77001",
        country: "United States",
        phone: "(555) 678-9012",
        is_active: false,
      },
    ],
  },
];

const practiceAreaLabels: Record<PracticeArea, string> = {
  personal_injury: "Personal Injury",
  family_law: "Family Law",
  criminal_defense: "Criminal Defense",
  corporate: "Corporate",
  real_estate: "Real Estate",
  estate_planning: "Estate Planning",
  immigration: "Immigration",
  employment: "Employment",
  bankruptcy: "Bankruptcy",
  intellectual_property: "Intellectual Property",
  litigation: "Litigation",
  tax_law: "Tax Law",
  environmental: "Environmental",
  healthcare: "Healthcare",
  insurance_defense: "Insurance Defense",
  workers_compensation: "Workers Compensation",
  medical_malpractice: "Medical Malpractice",
  class_action: "Class Action",
  appeals: "Appeals",
  other: "Other",
};

const firmSizeLabels: Record<FirmSize, string> = {
  solo: "Solo",
  small: "Small (2-10)",
  medium: "Medium (11-50)",
  large: "Large (51-200)",
  enterprise: "Enterprise (200+)",
};

export default function LawFirmsPage() {
  const [firms, setFirms] = useState<LawFirm[]>(mockLawFirms);
  const [loading, setLoading] = useState(true);
  const [viewMode, setViewMode] = useState<"grid" | "list">("grid");
  const [filters, setFilters] = useState<FirmFilters>({});
  const [showFilters, setShowFilters] = useState(false);

  useEffect(() => {
    // Simulate API loading
    const timer = setTimeout(() => setLoading(false), 800);
    return () => clearTimeout(timer);
  }, []);

  const filteredFirms = useMemo(() => {
    return firms.filter((firm) => {
      if (filters.search) {
        const searchLower = filters.search.toLowerCase();
        if (
          !firm.name.toLowerCase().includes(searchLower) &&
          !firm.legal_name.toLowerCase().includes(searchLower) &&
          !firm.practice_areas.some((area) =>
            practiceAreaLabels[area].toLowerCase().includes(searchLower),
          )
        ) {
          return false;
        }
      }

      if (filters.size?.length && !filters.size.includes(firm.size)) {
        return false;
      }

      if (filters.practice_areas?.length) {
        const hasMatchingArea = filters.practice_areas.some((area) =>
          firm.practice_areas.includes(area),
        );
        if (!hasMatchingArea) return false;
      }

      if (
        filters.health_status?.length &&
        !filters.health_status.includes(firm.health_status || "good")
      ) {
        return false;
      }

      if (
        filters.subscription_tier?.length &&
        !filters.subscription_tier.includes(firm.subscription_tier)
      ) {
        return false;
      }

      if (filters.location_state?.length) {
        const firmStates = firm.locations?.map((loc) => loc.state) || [];
        const hasMatchingState = filters.location_state.some((state) =>
          firmStates.includes(state),
        );
        if (!hasMatchingState) return false;
      }

      return true;
    });
  }, [firms, filters]);

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: "USD",
      minimumFractionDigits: 0,
    }).format(amount);
  };

  const getHealthStatusColor = (status: ClientHealthStatus) => {
    switch (status) {
      case "excellent":
        return "bg-green-100 text-green-800";
      case "good":
        return "bg-blue-100 text-blue-800";
      case "at_risk":
        return "bg-yellow-100 text-yellow-800";
      case "churned":
        return "bg-red-100 text-red-800";
      default:
        return "bg-gray-100 text-gray-800";
    }
  };

  const getHealthIcon = (status: ClientHealthStatus) => {
    switch (status) {
      case "excellent":
        return <CheckCircle className="w-4 h-4" />;
      case "good":
        return <TrendingUp className="w-4 h-4" />;
      case "at_risk":
        return <AlertTriangle className="w-4 h-4" />;
      case "churned":
        return <TrendingDown className="w-4 h-4" />;
      default:
        return <CheckCircle className="w-4 h-4" />;
    }
  };

  const FirmCard = ({ firm }: { firm: LawFirm }) => (
    <Card
      className={`p-6 hover:shadow-lg transition-shadow cursor-pointer ${!firm.is_active ? "opacity-60" : ""}`}
    >
      <div className="flex items-start justify-between mb-4">
        <div className="flex-1">
          <div className="flex items-center space-x-2 mb-2">
            <h3 className="text-lg font-semibold text-gray-900 truncate">
              {firm.name}
            </h3>
            <Badge
              variant="secondary"
              className={`${getHealthStatusColor(firm.health_status || "good")} text-xs`}
            >
              <span className="flex items-center space-x-1">
                {getHealthIcon(firm.health_status || "good")}
                <span>{firm.health_status || "good"}</span>
              </span>
            </Badge>
          </div>
          <p className="text-sm text-gray-600 mb-3">{firm.legal_name}</p>

          <div className="flex flex-wrap gap-1 mb-3">
            {firm.practice_areas.slice(0, 2).map((area) => (
              <Badge key={area} variant="outline" className="text-xs">
                {practiceAreaLabels[area]}
              </Badge>
            ))}
            {firm.practice_areas.length > 2 && (
              <Badge variant="outline" className="text-xs">
                +{firm.practice_areas.length - 2} more
              </Badge>
            )}
          </div>
        </div>

        <button className="p-1 hover:bg-gray-100 rounded">
          <MoreHorizontal className="w-5 h-5 text-gray-400" />
        </button>
      </div>

      <div className="grid grid-cols-2 gap-4 mb-4">
        <div>
          <p className="text-xs text-gray-500">Monthly Revenue</p>
          <p className="text-lg font-semibold text-gray-900">
            {formatCurrency(firm.monthly_revenue || 0)}
          </p>
        </div>
        <div>
          <p className="text-xs text-gray-500">ROI</p>
          <p className="text-lg font-semibold text-gray-900">
            {firm.roi || 0}x
          </p>
        </div>
      </div>

      <div className="flex items-center justify-between text-sm text-gray-600 mb-4">
        <span>{firm.active_matters} active matters</span>
        <span>{firmSizeLabels[firm.size]} firm</span>
      </div>

      {firm.locations && firm.locations[0] && (
        <div className="flex items-center text-sm text-gray-500 mb-4">
          <MapPin className="w-4 h-4 mr-1" />
          <span>
            {firm.locations[0].city}, {firm.locations[0].state}
          </span>
        </div>
      )}

      <div className="flex items-center justify-between">
        <Link
          href={`/team/firms/${firm.id}`}
          className="text-blue-600 hover:text-blue-700 text-sm font-medium flex items-center"
        >
          View Details
          <ExternalLink className="w-3 h-3 ml-1" />
        </Link>

        <div className="flex space-x-2">
          <button className="p-1 hover:bg-gray-100 rounded text-gray-400 hover:text-gray-600">
            <Edit className="w-4 h-4" />
          </button>
          <button className="p-1 hover:bg-gray-100 rounded text-gray-400 hover:text-gray-600">
            <Archive className="w-4 h-4" />
          </button>
        </div>
      </div>
    </Card>
  );

  const FirmListItem = ({ firm }: { firm: LawFirm }) => (
    <Card
      className={`p-4 hover:shadow-md transition-shadow cursor-pointer ${!firm.is_active ? "opacity-60" : ""}`}
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4 flex-1">
          <div className="flex-shrink-0">
            <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center">
              <Building className="w-6 h-6 text-blue-600" />
            </div>
          </div>

          <div className="flex-1 min-w-0">
            <div className="flex items-center space-x-2 mb-1">
              <h3 className="text-lg font-semibold text-gray-900 truncate">
                {firm.name}
              </h3>
              <Badge
                variant="secondary"
                className={`${getHealthStatusColor(firm.health_status || "good")} text-xs`}
              >
                {firm.health_status || "good"}
              </Badge>
            </div>

            <div className="flex items-center space-x-4 text-sm text-gray-600">
              <span>{firmSizeLabels[firm.size]}</span>
              <span>•</span>
              <span>{firm.subscription_tier}</span>
              <span>•</span>
              <span>{firm.active_matters} active matters</span>
              {firm.locations && firm.locations[0] && (
                <>
                  <span>•</span>
                  <span>
                    {firm.locations[0].city}, {firm.locations[0].state}
                  </span>
                </>
              )}
            </div>

            <div className="flex flex-wrap gap-1 mt-2">
              {firm.practice_areas.slice(0, 3).map((area) => (
                <Badge key={area} variant="outline" className="text-xs">
                  {practiceAreaLabels[area]}
                </Badge>
              ))}
              {firm.practice_areas.length > 3 && (
                <Badge variant="outline" className="text-xs">
                  +{firm.practice_areas.length - 3}
                </Badge>
              )}
            </div>
          </div>
        </div>

        <div className="flex items-center space-x-6">
          <div className="text-right">
            <p className="text-sm text-gray-500">Monthly Revenue</p>
            <p className="text-lg font-semibold text-gray-900">
              {formatCurrency(firm.monthly_revenue || 0)}
            </p>
          </div>

          <div className="text-right">
            <p className="text-sm text-gray-500">ROI</p>
            <p className="text-lg font-semibold text-gray-900">
              {firm.roi || 0}x
            </p>
          </div>

          <div className="flex items-center space-x-2">
            <Link
              href={`/team/firms/${firm.id}`}
              className="text-blue-600 hover:text-blue-700 text-sm font-medium"
            >
              View
            </Link>
            <button className="p-1 hover:bg-gray-100 rounded">
              <MoreHorizontal className="w-5 h-5 text-gray-400" />
            </button>
          </div>
        </div>
      </div>
    </Card>
  );

  if (loading) {
    return (
      <div className="p-6">
        <div className="animate-pulse">
          <div className="h-8 bg-gray-200 rounded w-1/4 mb-6"></div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="bg-white p-6 rounded-lg shadow-sm">
                <div className="h-6 bg-gray-200 rounded w-3/4 mb-4"></div>
                <div className="h-4 bg-gray-200 rounded w-1/2 mb-4"></div>
                <div className="space-y-2">
                  <div className="h-3 bg-gray-200 rounded"></div>
                  <div className="h-3 bg-gray-200 rounded w-5/6"></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Law Firm Clients</h1>
          <p className="text-gray-600 mt-2">
            Manage {filteredFirms.length} law firm clients •{" "}
            {filteredFirms.filter((f) => f.is_active).length} active
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <div className="flex bg-gray-100 rounded-lg p-1">
            <button
              onClick={() => setViewMode("grid")}
              className={`p-2 rounded transition-colors ${
                viewMode === "grid" ? "bg-white shadow-sm" : "hover:bg-gray-200"
              }`}
            >
              <Grid className="w-4 h-4" />
            </button>
            <button
              onClick={() => setViewMode("list")}
              className={`p-2 rounded transition-colors ${
                viewMode === "list" ? "bg-white shadow-sm" : "hover:bg-gray-200"
              }`}
            >
              <List className="w-4 h-4" />
            </button>
          </div>

          <button
            onClick={() => setShowFilters(!showFilters)}
            className={`flex items-center px-4 py-2 rounded-lg border transition-colors ${
              showFilters
                ? "bg-blue-50 border-blue-300"
                : "border-gray-300 hover:bg-gray-50"
            }`}
          >
            <Filter className="w-4 h-4 mr-2" />
            Filters
          </button>
        </div>
      </div>

      {/* Search and Filters */}
      <div className="mb-6 space-y-4">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5" />
          <input
            type="text"
            placeholder="Search law firms by name, practice area, or location..."
            className="w-full pl-10 pr-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            value={filters.search || ""}
            onChange={(e) =>
              setFilters((prev) => ({ ...prev, search: e.target.value }))
            }
          />
        </div>

        {showFilters && (
          <Card className="p-4">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Firm Size
                </label>
                <select
                  className="w-full p-2 border border-gray-300 rounded-lg"
                  value={filters.size?.[0] || ""}
                  onChange={(e) =>
                    setFilters((prev) => ({
                      ...prev,
                      size: e.target.value
                        ? [e.target.value as FirmSize]
                        : undefined,
                    }))
                  }
                >
                  <option value="">All Sizes</option>
                  {Object.entries(firmSizeLabels).map(([key, label]) => (
                    <option key={key} value={key}>
                      {label}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Health Status
                </label>
                <select
                  className="w-full p-2 border border-gray-300 rounded-lg"
                  value={filters.health_status?.[0] || ""}
                  onChange={(e) =>
                    setFilters((prev) => ({
                      ...prev,
                      health_status: e.target.value
                        ? [e.target.value as ClientHealthStatus]
                        : undefined,
                    }))
                  }
                >
                  <option value="">All Statuses</option>
                  <option value="excellent">Excellent</option>
                  <option value="good">Good</option>
                  <option value="at_risk">At Risk</option>
                  <option value="churned">Churned</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Subscription Tier
                </label>
                <select
                  className="w-full p-2 border border-gray-300 rounded-lg"
                  value={filters.subscription_tier?.[0] || ""}
                  onChange={(e) =>
                    setFilters((prev) => ({
                      ...prev,
                      subscription_tier: e.target.value
                        ? [e.target.value]
                        : undefined,
                    }))
                  }
                >
                  <option value="">All Tiers</option>
                  <option value="basic">Basic</option>
                  <option value="premium">Premium</option>
                  <option value="enterprise">Enterprise</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  State
                </label>
                <select
                  className="w-full p-2 border border-gray-300 rounded-lg"
                  value={filters.location_state?.[0] || ""}
                  onChange={(e) =>
                    setFilters((prev) => ({
                      ...prev,
                      location_state: e.target.value
                        ? [e.target.value]
                        : undefined,
                    }))
                  }
                >
                  <option value="">All States</option>
                  <option value="NY">New York</option>
                  <option value="CA">California</option>
                  <option value="IL">Illinois</option>
                  <option value="TX">Texas</option>
                  <option value="FL">Florida</option>
                </select>
              </div>
            </div>

            <div className="flex justify-end mt-4">
              <button
                onClick={() => setFilters({})}
                className="px-4 py-2 text-sm text-gray-600 hover:text-gray-800"
              >
                Clear Filters
              </button>
            </div>
          </Card>
        )}
      </div>

      {/* Law Firms Grid/List */}
      <div
        className={
          viewMode === "grid"
            ? "grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6"
            : "space-y-4"
        }
      >
        {filteredFirms.map((firm) =>
          viewMode === "grid" ? (
            <FirmCard key={firm.id} firm={firm} />
          ) : (
            <FirmListItem key={firm.id} firm={firm} />
          ),
        )}
      </div>

      {filteredFirms.length === 0 && (
        <div className="text-center py-12">
          <Building className="w-12 h-12 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">
            No law firms found
          </h3>
          <p className="text-gray-600">
            Try adjusting your search criteria or filters.
          </p>
        </div>
      )}
    </div>
  );
}
