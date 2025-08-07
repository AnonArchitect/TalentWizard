/**
 * API client for AI Sourcer backend integration.
 * Provides typed methods for all backend endpoints with error handling and auth.
 */

import axios, { AxiosInstance, AxiosResponse, AxiosError } from 'axios';
import { toast } from 'react-hot-toast';
import type {
  JDParseIn,
  JDParseOut,
  CandidateSearchIn,
  CandidateSearchOut,
  OutreachIn,
  OutreachOut,
  ShortlistIn,
  ShortlistOut,
  HealthCheck,
  ErrorResponse,
  CandidateProfile,
} from '@/types/api';

// API client configuration
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

class ApiClient {
  private client: AxiosInstance;
  private accessToken: string | null = null;

  constructor() {
    this.client = axios.create({
      baseURL: `${API_BASE_URL}/api/v1`,
      timeout: 30000, // 30 second timeout
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Request interceptor to add auth token
    this.client.interceptors.request.use(
      (config) => {
        if (this.accessToken) {
          config.headers.Authorization = `Bearer ${this.accessToken}`;
        }
        
        // Log API calls in development
        if (process.env.NODE_ENV === 'development') {
          console.log(`API Request: ${config.method?.toUpperCase()} ${config.url}`, {
            data: config.data,
            params: config.params,
          });
        }
        
        return config;
      },
      (error) => {
        console.error('API Request Error:', error);
        return Promise.reject(error);
      }
    );

    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response: AxiosResponse) => {
        // Log successful responses in development
        if (process.env.NODE_ENV === 'development') {
          console.log(`API Response: ${response.status} ${response.config.url}`, response.data);
        }
        return response;
      },
      (error: AxiosError<ErrorResponse>) => {
        this.handleApiError(error);
        return Promise.reject(error);
      }
    );
  }

  /**
   * Set authentication token for API requests
   */
  setAccessToken(token: string | null) {
    this.accessToken = token;
  }

  /**
   * Handle API errors with user-friendly messages
   */
  private handleApiError(error: AxiosError<ErrorResponse>) {
    const status = error.response?.status;
    const errorData = error.response?.data;

    console.error('API Error:', {
      status,
      url: error.config?.url,
      method: error.config?.method,
      data: errorData,
    });

    // Handle different error types
    switch (status) {
      case 401:
        toast.error('Authentication required. Please log in.');
        // Redirect to login or refresh token
        break;
      case 403:
        toast.error('Access denied. You don\'t have permission for this action.');
        break;
      case 404:
        toast.error('Resource not found.');
        break;
      case 422:
        // Validation errors
        if (errorData?.details) {
          const validationErrors = errorData.details
            .map((detail) => `${detail.field}: ${detail.message}`)
            .join(', ');
          toast.error(`Validation error: ${validationErrors}`);
        } else {
          toast.error('Invalid request data.');
        }
        break;
      case 429:
        toast.error('Too many requests. Please wait a moment and try again.');
        break;
      case 500:
        toast.error('Server error. Please try again later.');
        break;
      default:
        if (error.code === 'ECONNABORTED') {
          toast.error('Request timeout. Please check your connection.');
        } else if (error.message.includes('Network Error')) {
          toast.error('Network error. Please check your connection.');
        } else {
          toast.error(errorData?.message || 'An unexpected error occurred.');
        }
    }
  }

  // ========================= JOB DESCRIPTION PARSING =========================

  /**
   * Parse job description and extract requirements
   */
  async parseJobDescription(data: JDParseIn): Promise<JDParseOut> {
    const response = await this.client.post<JDParseOut>('/parse_jd/', data);
    return response.data;
  }

  /**
   * Get parsed job details
   */
  async getJob(jobId: string): Promise<JDParseOut> {
    const response = await this.client.get<JDParseOut>(`/parse_jd/${jobId}`);
    return response.data;
  }

  /**
   * Update job requirements
   */
  async updateJob(jobId: string, updates: Partial<JDParseOut>): Promise<JDParseOut> {
    const response = await this.client.put<JDParseOut>(`/parse_jd/${jobId}`, updates);
    return response.data;
  }

  // ========================= CANDIDATE SEARCH =========================

  /**
   * Search for candidates across multiple platforms
   */
  async searchCandidates(jobId: string, searchParams: CandidateSearchIn): Promise<CandidateSearchOut> {
    const response = await this.client.post<CandidateSearchOut>(
      `/jobs/${jobId}/candidates`,
      searchParams
    );
    return response.data;
  }

  /**
   * Get candidates for a specific job
   */
  async getJobCandidates(
    jobId: string,
    params?: {
      skip?: number;
      limit?: number;
      min_score?: number;
      shortlisted_only?: boolean;
    }
  ): Promise<CandidateProfile[]> {
    const response = await this.client.get<CandidateProfile[]>(`/jobs/${jobId}/candidates`, {
      params,
    });
    return response.data;
  }

  /**
   * Shortlist candidates
   */
  async shortlistCandidates(jobId: string, shortlistData: ShortlistIn): Promise<ShortlistOut> {
    const response = await this.client.post<ShortlistOut>(`/jobs/${jobId}/shortlist`, shortlistData);
    return response.data;
  }

  // ========================= OUTREACH MESSAGES =========================

  /**
   * Generate outreach message for a candidate
   */
  async generateOutreach(
    jobId: string,
    candidateId: string,
    messageParams: OutreachIn
  ): Promise<OutreachOut> {
    const response = await this.client.post<OutreachOut>(
      `/jobs/${jobId}/candidates/${candidateId}/outreach`,
      messageParams
    );
    return response.data;
  }

  /**
   * Generate bulk outreach messages
   */
  async generateBulkOutreach(
    jobId: string,
    candidateIds: string[],
    messageParams: OutreachIn
  ): Promise<OutreachOut[]> {
    const response = await this.client.post<OutreachOut[]>(`/jobs/${jobId}/outreach/bulk`, {
      ...messageParams,
      candidate_ids: candidateIds,
    });
    return response.data;
  }

  /**
   * Get messages for a candidate
   */
  async getCandidateMessages(jobId: string, candidateId: string): Promise<OutreachOut[]> {
    const response = await this.client.get<OutreachOut[]>(
      `/jobs/${jobId}/candidates/${candidateId}/messages`
    );
    return response.data;
  }

  // ========================= HEALTH AND MONITORING =========================

  /**
   * Check API health status
   */
  async healthCheck(): Promise<HealthCheck> {
    const response = await this.client.get<HealthCheck>('/health', {
      baseURL: API_BASE_URL, // Use root path for health check
    });
    return response.data;
  }

  // ========================= UTILITY METHODS =========================

  /**
   * Upload file (for future file upload features)
   */
  async uploadFile(file: File, path: string): Promise<{ url: string }> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await this.client.post(`/upload/${path}`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });

    return response.data;
  }

  /**
   * Cancel ongoing request (for search cancellation)
   */
  cancelRequest(requestId: string) {
    // Implementation would depend on how we track ongoing requests
    console.log(`Cancelling request: ${requestId}`);
  }
}

// Create singleton instance
export const apiClient = new ApiClient();

// Export typed API methods for easier use
export const api = {
  // Job Description
  parseJobDescription: (data: JDParseIn) => apiClient.parseJobDescription(data),
  getJob: (jobId: string) => apiClient.getJob(jobId),
  updateJob: (jobId: string, updates: Partial<JDParseOut>) => apiClient.updateJob(jobId, updates),

  // Candidates
  searchCandidates: (jobId: string, params: CandidateSearchIn) =>
    apiClient.searchCandidates(jobId, params),
  getJobCandidates: (jobId: string, params?: any) => apiClient.getJobCandidates(jobId, params),
  shortlistCandidates: (jobId: string, data: ShortlistIn) =>
    apiClient.shortlistCandidates(jobId, data),

  // Outreach
  generateOutreach: (jobId: string, candidateId: string, params: OutreachIn) =>
    apiClient.generateOutreach(jobId, candidateId, params),
  generateBulkOutreach: (jobId: string, candidateIds: string[], params: OutreachIn) =>
    apiClient.generateBulkOutreach(jobId, candidateIds, params),
  getCandidateMessages: (jobId: string, candidateId: string) =>
    apiClient.getCandidateMessages(jobId, candidateId),

  // Health
  healthCheck: () => apiClient.healthCheck(),

  // Utility
  setAccessToken: (token: string | null) => apiClient.setAccessToken(token),
};

export default apiClient;