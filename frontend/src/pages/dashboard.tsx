/**
 * Dashboard page with overview stats and recent activity.
 */

import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  FileText,
  Users,
  MessageSquare,
  TrendingUp,
  Star,
  Clock,
  Plus,
  ArrowRight,
} from 'lucide-react';
import { useRouter } from 'next/router';
import Layout from '@/components/Layout';
import Card, { CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import Button from '@/components/ui/Button';
import Badge from '@/components/ui/Badge';
import { useRequireAuth } from '@/hooks/useAuth';
import { api } from '@/lib/api-client';
import type { DashboardStats } from '@/types/api';

// Mock data for dashboard stats (in real app, this would come from API)
const mockStats: DashboardStats = {
  total_jobs: 12,
  total_candidates: 347,
  shortlisted_candidates: 28,
  messages_sent: 15,
  response_rate: 23.5,
  avg_candidate_score: 72.3,
};

// Mock recent activity data
const recentJobs = [
  {
    id: '1',
    title: 'Senior Full Stack Developer',
    company: 'TechCorp Inc',
    candidates: 45,
    shortlisted: 8,
    status: 'completed',
    created_at: '2024-01-15T10:30:00Z',
  },
  {
    id: '2',
    title: 'Python Backend Engineer',
    company: 'DataFlow Systems',
    candidates: 32,
    shortlisted: 5,
    status: 'searching',
    created_at: '2024-01-14T14:20:00Z',
  },
  {
    id: '3',
    title: 'React Frontend Developer',
    company: 'UI Innovations',
    candidates: 28,
    shortlisted: 6,
    status: 'completed',
    created_at: '2024-01-13T09:15:00Z',
  },
];

const recentCandidates = [
  {
    id: '1',
    name: 'Sarah Chen',
    title: 'Senior Python Developer',
    score: 89,
    skills: ['Python', 'FastAPI', 'PostgreSQL'],
    platform: 'GitHub',
    shortlisted: true,
  },
  {
    id: '2',
    name: 'Alex Rodriguez',
    title: 'Full Stack Engineer',
    score: 84,
    skills: ['React', 'Node.js', 'TypeScript'],
    platform: 'Stack Overflow',
    shortlisted: false,
  },
  {
    id: '3',
    name: 'Michael Kim',
    title: 'Data Scientist',
    score: 91,
    skills: ['Python', 'Machine Learning', 'TensorFlow'],
    platform: 'Kaggle',
    shortlisted: true,
  },
];

export default function DashboardPage() {
  const router = useRouter();
  const { user, loading } = useRequireAuth();
  const [stats, setStats] = useState<DashboardStats>(mockStats);
  const [healthStatus, setHealthStatus] = useState<'healthy' | 'degraded' | 'unhealthy'>('healthy');

  // Check API health on mount
  useEffect(() => {
    const checkHealth = async () => {
      try {
        const health = await api.healthCheck();
        setHealthStatus(health.status);
      } catch (error) {
        setHealthStatus('unhealthy');
      }
    };

    checkHealth();
  }, []);

  if (loading) {
    return (
      <Layout title="Dashboard">
        <div className="animate-pulse space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {[...Array(4)].map((_, i) => (
              <div key={i} className="h-32 bg-secondary-200 rounded-lg" />
            ))}
          </div>
        </div>
      </Layout>
    );
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'success';
      case 'searching':
        return 'warning';
      case 'error':
        return 'error';
      default:
        return 'default';
    }
  };

  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-success-600';
    if (score >= 60) return 'text-warning-600';
    return 'text-error-600';
  };

  return (
    <Layout 
      title="Dashboard" 
      description="Overview of your candidate sourcing activities"
    >
      <div className="space-y-8">
        {/* Welcome Section */}
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-bold text-secondary-900">
              Welcome back, {user?.user_metadata?.name || user?.email?.split('@')[0] || 'User'}!
            </h2>
            <p className="text-secondary-600 mt-1">
              Here's what's happening with your candidate sourcing
            </p>
          </div>
          
          <div className="flex gap-3">
            <Button
              variant="outline"
              onClick={() => router.push('/candidates')}
              leftIcon={<Users className="h-4 w-4" />}
            >
              View Candidates
            </Button>
            <Button
              onClick={() => router.push('/parse')}
              leftIcon={<Plus className="h-4 w-4" />}
            >
              Parse New Job
            </Button>
          </div>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
          >
            <Card>
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-secondary-600">Total Jobs</p>
                    <p className="text-3xl font-bold text-secondary-900">{stats.total_jobs}</p>
                  </div>
                  <div className="w-12 h-12 bg-primary-100 rounded-lg flex items-center justify-center">
                    <FileText className="h-6 w-6 text-primary-600" />
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
          >
            <Card>
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-secondary-600">Total Candidates</p>
                    <p className="text-3xl font-bold text-secondary-900">{stats.total_candidates}</p>
                  </div>
                  <div className="w-12 h-12 bg-success-100 rounded-lg flex items-center justify-center">
                    <Users className="h-6 w-6 text-success-600" />
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
          >
            <Card>
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-secondary-600">Shortlisted</p>
                    <p className="text-3xl font-bold text-secondary-900">{stats.shortlisted_candidates}</p>
                  </div>
                  <div className="w-12 h-12 bg-warning-100 rounded-lg flex items-center justify-center">
                    <Star className="h-6 w-6 text-warning-600" />
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.4 }}
          >
            <Card>
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-secondary-600">Messages Sent</p>
                    <p className="text-3xl font-bold text-secondary-900">{stats.messages_sent}</p>
                  </div>
                  <div className="w-12 h-12 bg-error-100 rounded-lg flex items-center justify-center">
                    <MessageSquare className="h-6 w-6 text-error-600" />
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        </div>

        {/* Performance Metrics */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.5 }}
          >
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <TrendingUp className="h-5 w-5 text-primary-600" />
                  Performance Metrics
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-secondary-600">Response Rate</span>
                  <span className="text-lg font-semibold text-success-600">
                    {stats.response_rate}%
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-secondary-600">Avg. Candidate Score</span>
                  <span className="text-lg font-semibold text-primary-600">
                    {stats.avg_candidate_score}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-secondary-600">API Status</span>
                  <Badge variant={healthStatus === 'healthy' ? 'success' : healthStatus === 'degraded' ? 'warning' : 'error'}>
                    {healthStatus.charAt(0).toUpperCase() + healthStatus.slice(1)}
                  </Badge>
                </div>
              </CardContent>
            </Card>
          </motion.div>

          {/* Recent Jobs */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.6 }}
          >
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardTitle className="flex items-center gap-2">
                    <Clock className="h-5 w-5 text-primary-600" />
                    Recent Jobs
                  </CardTitle>
                  <Button variant="ghost" size="sm" onClick={() => router.push('/jobs')}>
                    View All
                    <ArrowRight className="h-4 w-4 ml-1" />
                  </Button>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                {recentJobs.map((job) => (
                  <div key={job.id} className="flex items-center justify-between p-3 bg-secondary-50 rounded-lg">
                    <div className="flex-1">
                      <h4 className="font-medium text-secondary-900 text-sm">{job.title}</h4>
                      <p className="text-xs text-secondary-600">{job.company}</p>
                      <div className="flex items-center gap-4 mt-1 text-xs text-secondary-500">
                        <span>{job.candidates} candidates</span>
                        <span>{job.shortlisted} shortlisted</span>
                      </div>
                    </div>
                    <Badge variant={getStatusColor(job.status)} size="sm">
                      {job.status}
                    </Badge>
                  </div>
                ))}
              </CardContent>
            </Card>
          </motion.div>
        </div>

        {/* Recent Candidates */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.7 }}
        >
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="flex items-center gap-2">
                  <Users className="h-5 w-5 text-primary-600" />
                  Top Recent Candidates
                </CardTitle>
                <Button variant="ghost" size="sm" onClick={() => router.push('/candidates')}>
                  View All
                  <ArrowRight className="h-4 w-4 ml-1" />
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {recentCandidates.map((candidate) => (
                  <div key={candidate.id} className="p-4 bg-secondary-50 rounded-lg">
                    <div className="flex items-center justify-between mb-2">
                      <h4 className="font-medium text-secondary-900">{candidate.name}</h4>
                      <span className={`text-lg font-bold ${getScoreColor(candidate.score)}`}>
                        {candidate.score}
                      </span>
                    </div>
                    <p className="text-sm text-secondary-600 mb-2">{candidate.title}</p>
                    <div className="flex flex-wrap gap-1 mb-2">
                      {candidate.skills.slice(0, 2).map((skill, index) => (
                        <Badge key={index} variant="secondary" size="sm">
                          {skill}
                        </Badge>
                      ))}
                      {candidate.skills.length > 2 && (
                        <Badge variant="outline" size="sm">
                          +{candidate.skills.length - 2}
                        </Badge>
                      )}
                    </div>
                    <div className="flex items-center justify-between text-xs">
                      <span className="text-secondary-500">From {candidate.platform}</span>
                      {candidate.shortlisted && (
                        <Badge variant="success" size="sm">
                          Shortlisted
                        </Badge>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </motion.div>
      </div>
    </Layout>
  );
}