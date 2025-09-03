"use client";

import { useState, useEffect } from "react";
import {
  Users,
  Plus,
  CheckCircle,
  Clock,
  AlertTriangle,
  Calendar,
  Filter,
  Search,
  MoreHorizontal,
  Flag,
  User,
  Building,
  Send,
  Edit,
} from "lucide-react";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import type { TaskAssignment, LawFirm, FirmUser } from "@/types";

// Extended mock data for team collaboration
const mockTasks: TaskAssignment[] = [
  {
    id: "1",
    firm_id: "1",
    assigned_to_id: "1",
    assigned_by_id: "2",
    title: "Review Smith & Associates Campaign Performance",
    description:
      "Analyze Q1 personal injury campaign results and prepare optimization recommendations for the managing partner.",
    priority: "high",
    status: "in_progress",
    due_date: "2024-03-02T17:00:00Z",
    matter_id: "1",
    client_id: "1",
    created_at: "2024-02-26T10:30:00Z",
    updated_at: "2024-02-28T14:22:00Z",
  },
  {
    id: "2",
    firm_id: "2",
    assigned_to_id: "3",
    assigned_by_id: "1",
    title: "Update Johnson Legal SEO Strategy",
    description:
      "Research new keywords for family law practice and update content calendar for March.",
    priority: "medium",
    status: "pending",
    due_date: "2024-03-05T12:00:00Z",
    created_at: "2024-02-27T09:15:00Z",
    updated_at: "2024-02-27T09:15:00Z",
  },
  {
    id: "3",
    firm_id: "1",
    assigned_to_id: "2",
    assigned_by_id: "1",
    title: "Configure Lead Qualification Bot",
    description:
      "Set up automated lead scoring and qualification rules for workers compensation inquiries.",
    priority: "high",
    status: "completed",
    due_date: "2024-02-28T15:00:00Z",
    created_at: "2024-02-25T11:20:00Z",
    updated_at: "2024-02-28T09:45:00Z",
  },
  {
    id: "4",
    firm_id: "3",
    assigned_to_id: "4",
    assigned_by_id: "1",
    title: "Resolve Facebook Ads API Issues",
    description:
      "Investigate and fix the Facebook API rate limiting errors affecting campaign performance.",
    priority: "urgent",
    status: "in_progress",
    due_date: "2024-03-01T10:00:00Z",
    created_at: "2024-02-28T08:30:00Z",
    updated_at: "2024-02-28T11:15:00Z",
  },
  {
    id: "5",
    firm_id: "2",
    assigned_to_id: "1",
    assigned_by_id: "3",
    title: "Create Case Study Report",
    description:
      "Document the successful $1.2M personal injury settlement for use in marketing materials.",
    priority: "medium",
    status: "pending",
    due_date: "2024-03-08T16:00:00Z",
    created_at: "2024-02-27T14:45:00Z",
    updated_at: "2024-02-27T14:45:00Z",
  },
  {
    id: "6",
    firm_id: "1",
    assigned_to_id: "2",
    assigned_by_id: "1",
    title: "Monthly Performance Review",
    description:
      "Prepare comprehensive monthly report covering all active campaigns and ROI metrics.",
    priority: "low",
    status: "completed",
    due_date: "2024-02-29T23:59:00Z",
    created_at: "2024-02-20T16:00:00Z",
    updated_at: "2024-02-28T18:30:00Z",
  },
];

const mockFirms: LawFirm[] = [
  {
    id: "1",
    name: "Smith & Associates",
    legal_name: "Smith & Associates Law Firm LLC",
    size: "medium",
    practice_areas: ["personal_injury"],
    subscription_tier: "premium",
    is_active: true,
    created_at: "2024-01-15T10:30:00Z",
    updated_at: "2024-02-28T14:22:00Z",
  },
  {
    id: "2",
    name: "Johnson Legal Group",
    legal_name: "Johnson Legal Group PC",
    size: "large",
    practice_areas: ["family_law"],
    subscription_tier: "enterprise",
    is_active: true,
    created_at: "2023-11-20T09:15:00Z",
    updated_at: "2024-02-27T16:45:00Z",
  },
];

const mockUsers: FirmUser[] = [
  {
    id: "1",
    firm_id: "1",
    email: "john.manager@hodos.com",
    first_name: "John",
    last_name: "Manager",
    role: "marketing_admin",
    is_attorney: false,
    is_active: true,
    can_manage_campaigns: true,
    can_view_analytics: true,
  },
  {
    id: "2",
    firm_id: "1",
    email: "sarah.specialist@hodos.com",
    first_name: "Sarah",
    last_name: "Specialist",
    role: "marketing_admin",
    is_attorney: false,
    is_active: true,
    can_manage_campaigns: true,
    can_view_analytics: true,
  },
  {
    id: "3",
    firm_id: "2",
    email: "mike.analyst@hodos.com",
    first_name: "Mike",
    last_name: "Analyst",
    role: "marketing_admin",
    is_attorney: false,
    is_active: true,
    can_manage_campaigns: false,
    can_view_analytics: true,
  },
  {
    id: "4",
    firm_id: "3",
    email: "lisa.technician@hodos.com",
    first_name: "Lisa",
    last_name: "Technician",
    role: "it_admin",
    is_attorney: false,
    is_active: true,
    can_manage_campaigns: false,
    can_view_analytics: false,
  },
];

const mockComments = [
  {
    id: "1",
    task_id: "1",
    user_id: "1",
    content:
      "I've completed the initial analysis. The ROI has improved by 15% since last month.",
    created_at: "2024-02-28T09:30:00Z",
  },
  {
    id: "2",
    task_id: "1",
    user_id: "2",
    content:
      "Great work! Can you also include competitor analysis in the final report?",
    created_at: "2024-02-28T10:15:00Z",
  },
  {
    id: "3",
    task_id: "4",
    user_id: "4",
    content:
      "I've identified the issue. Facebook updated their API rate limits. Working on a fix now.",
    created_at: "2024-02-28T11:45:00Z",
  },
];

export default function TasksPage() {
  const [tasks, setTasks] = useState<TaskAssignment[]>(mockTasks);
  const [firms] = useState<LawFirm[]>(mockFirms);
  const [users] = useState<FirmUser[]>(mockUsers);
  const [loading, setLoading] = useState(true);
  const [selectedStatus, setSelectedStatus] = useState<string>("");
  const [selectedPriority, setSelectedPriority] = useState<string>("");
  const [selectedFirm, setSelectedFirm] = useState<string>("");
  const [searchQuery, setSearchQuery] = useState("");
  const [showFilters, setShowFilters] = useState(false);
  const [selectedTask, setSelectedTask] = useState<TaskAssignment | null>(null);
  const [showTaskDetail, setShowTaskDetail] = useState(false);
  const [newComment, setNewComment] = useState("");

  useEffect(() => {
    // Simulate API loading
    const timer = setTimeout(() => setLoading(false), 800);
    return () => clearTimeout(timer);
  }, []);

  const filteredTasks = tasks.filter((task) => {
    if (selectedStatus && task.status !== selectedStatus) return false;
    if (selectedPriority && task.priority !== selectedPriority) return false;
    if (selectedFirm && task.firm_id !== selectedFirm) return false;
    if (searchQuery) {
      const query = searchQuery.toLowerCase();
      if (
        !task.title.toLowerCase().includes(query) &&
        !task.description.toLowerCase().includes(query)
      ) {
        return false;
      }
    }
    return true;
  });

  const getStatusColor = (status: string) => {
    switch (status) {
      case "pending":
        return "bg-yellow-100 text-yellow-800";
      case "in_progress":
        return "bg-blue-100 text-blue-800";
      case "completed":
        return "bg-green-100 text-green-800";
      case "cancelled":
        return "bg-red-100 text-red-800";
      default:
        return "bg-gray-100 text-gray-800";
    }
  };

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case "urgent":
        return "bg-red-100 text-red-800";
      case "high":
        return "bg-orange-100 text-orange-800";
      case "medium":
        return "bg-yellow-100 text-yellow-800";
      case "low":
        return "bg-green-100 text-green-800";
      default:
        return "bg-gray-100 text-gray-800";
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "pending":
        return <Clock className="w-4 h-4" />;
      case "in_progress":
        return <AlertTriangle className="w-4 h-4" />;
      case "completed":
        return <CheckCircle className="w-4 h-4" />;
      default:
        return <Clock className="w-4 h-4" />;
    }
  };

  const formatDate = (date: string) => {
    return new Date(date).toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  const isOverdue = (dueDate: string) => {
    return new Date(dueDate) < new Date();
  };

  const getUserName = (userId: string) => {
    const user = users.find((u) => u.id === userId);
    return user ? `${user.first_name} ${user.last_name}` : "Unknown User";
  };

  const getFirmName = (firmId: string) => {
    const firm = firms.find((f) => f.id === firmId);
    return firm ? firm.name : "Unknown Firm";
  };

  const updateTaskStatus = (taskId: string, newStatus: string) => {
    setTasks((prev) =>
      prev.map((task) =>
        task.id === taskId
          ? {
              ...task,
              status: newStatus as TaskAssignment["status"],
              updated_at: new Date().toISOString(),
            }
          : task,
      ),
    );
  };

  const handleAddComment = () => {
    if (!newComment.trim() || !selectedTask) return;

    // In a real app, this would make an API call
    console.log("Adding comment:", newComment, "to task:", selectedTask.id);
    setNewComment("");
  };

  const TaskCard = ({ task }: { task: TaskAssignment }) => {
    const overdue =
      task.status !== "completed" && task.due_date && isOverdue(task.due_date);

    return (
      <Card
        className="p-4 hover:shadow-md transition-shadow cursor-pointer"
        onClick={() => {
          setSelectedTask(task);
          setShowTaskDetail(true);
        }}
      >
        <div className="flex items-start justify-between mb-3">
          <div className="flex items-center space-x-2">
            <Badge
              className={`${getStatusColor(task.status)} flex items-center space-x-1`}
            >
              {getStatusIcon(task.status)}
              <span className="capitalize">
                {task.status.replace("_", " ")}
              </span>
            </Badge>
            <Badge className={getPriorityColor(task.priority)}>
              <Flag className="w-3 h-3 mr-1" />
              {task.priority}
            </Badge>
          </div>

          <button className="p-1 hover:bg-gray-100 rounded">
            <MoreHorizontal className="w-4 h-4 text-gray-400" />
          </button>
        </div>

        <h3 className="font-semibold text-gray-900 mb-2">{task.title}</h3>
        <p className="text-sm text-gray-600 mb-3 line-clamp-2">
          {task.description}
        </p>

        <div className="flex items-center justify-between text-sm text-gray-500 mb-3">
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-1">
              <User className="w-3 h-3" />
              <span>{getUserName(task.assigned_to_id)}</span>
            </div>
            <div className="flex items-center space-x-1">
              <Building className="w-3 h-3" />
              <span>{getFirmName(task.firm_id)}</span>
            </div>
          </div>
        </div>

        {task.due_date && (
          <div
            className={`flex items-center space-x-1 text-sm ${
              overdue ? "text-red-600" : "text-gray-500"
            }`}
          >
            <Calendar className="w-3 h-3" />
            <span>Due: {formatDate(task.due_date)}</span>
            {overdue && (
              <span className="text-red-600 font-medium">• Overdue</span>
            )}
          </div>
        )}
      </Card>
    );
  };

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

  const pendingTasks = tasks.filter((t) => t.status === "pending").length;
  const inProgressTasks = tasks.filter(
    (t) => t.status === "in_progress",
  ).length;
  const completedTasks = tasks.filter((t) => t.status === "completed").length;
  const overdueTasks = tasks.filter(
    (t) => t.status !== "completed" && t.due_date && isOverdue(t.due_date),
  ).length;

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">
            Team Collaboration
          </h1>
          <p className="text-gray-600 mt-2">
            Manage tasks and communication across {firms.length} law firm
            clients
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <button className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 flex items-center">
            <Plus className="w-4 h-4 mr-2" />
            New Task
          </button>
        </div>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Pending Tasks</p>
              <p className="text-2xl font-bold text-yellow-600">
                {pendingTasks}
              </p>
            </div>
            <div className="w-12 h-12 bg-yellow-100 rounded-lg flex items-center justify-center">
              <Clock className="w-6 h-6 text-yellow-600" />
            </div>
          </div>
        </Card>

        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">In Progress</p>
              <p className="text-2xl font-bold text-blue-600">
                {inProgressTasks}
              </p>
            </div>
            <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center">
              <AlertTriangle className="w-6 h-6 text-blue-600" />
            </div>
          </div>
        </Card>

        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Completed</p>
              <p className="text-2xl font-bold text-green-600">
                {completedTasks}
              </p>
            </div>
            <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center">
              <CheckCircle className="w-6 h-6 text-green-600" />
            </div>
          </div>
        </Card>

        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Overdue</p>
              <p className="text-2xl font-bold text-red-600">{overdueTasks}</p>
            </div>
            <div className="w-12 h-12 bg-red-100 rounded-lg flex items-center justify-center">
              <AlertTriangle className="w-6 h-6 text-red-600" />
            </div>
          </div>
        </Card>
      </div>

      {/* Filters and Search */}
      <div className="mb-6 space-y-4">
        <div className="flex items-center justify-between">
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5" />
            <input
              type="text"
              placeholder="Search tasks..."
              className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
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

        {showFilters && (
          <Card className="p-4">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Status
                </label>
                <select
                  className="w-full p-2 border border-gray-300 rounded-lg"
                  value={selectedStatus}
                  onChange={(e) => setSelectedStatus(e.target.value)}
                >
                  <option value="">All Statuses</option>
                  <option value="pending">Pending</option>
                  <option value="in_progress">In Progress</option>
                  <option value="completed">Completed</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Priority
                </label>
                <select
                  className="w-full p-2 border border-gray-300 rounded-lg"
                  value={selectedPriority}
                  onChange={(e) => setSelectedPriority(e.target.value)}
                >
                  <option value="">All Priorities</option>
                  <option value="urgent">Urgent</option>
                  <option value="high">High</option>
                  <option value="medium">Medium</option>
                  <option value="low">Low</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Law Firm
                </label>
                <select
                  className="w-full p-2 border border-gray-300 rounded-lg"
                  value={selectedFirm}
                  onChange={(e) => setSelectedFirm(e.target.value)}
                >
                  <option value="">All Firms</option>
                  {firms.map((firm) => (
                    <option key={firm.id} value={firm.id}>
                      {firm.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex items-end">
                <button
                  onClick={() => {
                    setSelectedStatus("");
                    setSelectedPriority("");
                    setSelectedFirm("");
                    setSearchQuery("");
                  }}
                  className="px-4 py-2 text-sm text-gray-600 hover:text-gray-800"
                >
                  Clear Filters
                </button>
              </div>
            </div>
          </Card>
        )}
      </div>

      {/* Tasks Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {filteredTasks.map((task) => (
          <TaskCard key={task.id} task={task} />
        ))}
      </div>

      {filteredTasks.length === 0 && (
        <div className="text-center py-12">
          <Users className="w-12 h-12 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">
            No tasks found
          </h3>
          <p className="text-gray-600">
            Try adjusting your search criteria or filters.
          </p>
        </div>
      )}

      {/* Task Detail Modal */}
      {showTaskDetail && selectedTask && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg w-full max-w-2xl mx-4 max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-gray-200">
              <div className="flex items-start justify-between">
                <div>
                  <h2 className="text-xl font-semibold text-gray-900 mb-2">
                    {selectedTask.title}
                  </h2>
                  <div className="flex items-center space-x-2">
                    <Badge className={getStatusColor(selectedTask.status)}>
                      {selectedTask.status.replace("_", " ")}
                    </Badge>
                    <Badge className={getPriorityColor(selectedTask.priority)}>
                      {selectedTask.priority}
                    </Badge>
                  </div>
                </div>

                <button
                  onClick={() => setShowTaskDetail(false)}
                  className="text-gray-400 hover:text-gray-600"
                >
                  ×
                </button>
              </div>
            </div>

            <div className="p-6">
              <div className="space-y-6">
                <div>
                  <h3 className="font-medium text-gray-900 mb-2">
                    Description
                  </h3>
                  <p className="text-gray-600">{selectedTask.description}</p>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <h3 className="font-medium text-gray-900 mb-2">
                      Assigned To
                    </h3>
                    <p className="text-gray-600">
                      {getUserName(selectedTask.assigned_to_id)}
                    </p>
                  </div>
                  <div>
                    <h3 className="font-medium text-gray-900 mb-2">Law Firm</h3>
                    <p className="text-gray-600">
                      {getFirmName(selectedTask.firm_id)}
                    </p>
                  </div>
                </div>

                {selectedTask.due_date && (
                  <div>
                    <h3 className="font-medium text-gray-900 mb-2">Due Date</h3>
                    <p
                      className={`${isOverdue(selectedTask.due_date) && selectedTask.status !== "completed" ? "text-red-600" : "text-gray-600"}`}
                    >
                      {formatDate(selectedTask.due_date)}
                      {isOverdue(selectedTask.due_date) &&
                        selectedTask.status !== "completed" && (
                          <span className="ml-2 text-red-600 font-medium">
                            • Overdue
                          </span>
                        )}
                    </p>
                  </div>
                )}

                <div>
                  <h3 className="font-medium text-gray-900 mb-2">Actions</h3>
                  <div className="flex space-x-2">
                    {selectedTask.status === "pending" && (
                      <button
                        onClick={() =>
                          updateTaskStatus(selectedTask.id, "in_progress")
                        }
                        className="bg-blue-600 text-white px-3 py-1 rounded text-sm hover:bg-blue-700"
                      >
                        Start Task
                      </button>
                    )}
                    {selectedTask.status === "in_progress" && (
                      <button
                        onClick={() =>
                          updateTaskStatus(selectedTask.id, "completed")
                        }
                        className="bg-green-600 text-white px-3 py-1 rounded text-sm hover:bg-green-700"
                      >
                        Mark Complete
                      </button>
                    )}
                    <button className="border border-gray-300 text-gray-700 px-3 py-1 rounded text-sm hover:bg-gray-50">
                      <Edit className="w-3 h-3 mr-1 inline" />
                      Edit
                    </button>
                  </div>
                </div>

                <div>
                  <h3 className="font-medium text-gray-900 mb-3">Comments</h3>
                  <div className="space-y-3">
                    {mockComments
                      .filter((comment) => comment.task_id === selectedTask.id)
                      .map((comment) => (
                        <div
                          key={comment.id}
                          className="bg-gray-50 p-3 rounded-lg"
                        >
                          <div className="flex items-center justify-between mb-2">
                            <span className="font-medium text-sm">
                              {getUserName(comment.user_id)}
                            </span>
                            <span className="text-xs text-gray-500">
                              {formatDate(comment.created_at)}
                            </span>
                          </div>
                          <p className="text-sm text-gray-700">
                            {comment.content}
                          </p>
                        </div>
                      ))}

                    <div className="flex space-x-2">
                      <input
                        type="text"
                        placeholder="Add a comment..."
                        value={newComment}
                        onChange={(e) => setNewComment(e.target.value)}
                        className="flex-1 p-2 border border-gray-300 rounded-lg text-sm"
                        onKeyDown={(e) =>
                          e.key === "Enter" && handleAddComment()
                        }
                      />
                      <button
                        onClick={handleAddComment}
                        className="bg-blue-600 text-white p-2 rounded-lg hover:bg-blue-700"
                      >
                        <Send className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
