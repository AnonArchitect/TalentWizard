/**
 * Job description parsing page.
 */

import React, { useState } from 'react';
import { useRouter } from 'next/router';
import { motion } from 'framer-motion';
import Layout from '@/components/Layout';
import JobDescriptionForm from '@/components/JobDescriptionForm';
import Card, { CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import Badge from '@/components/ui/Badge';
import Button from '@/components/ui/Button';
import { CheckCircle2, MapPin, Building2, Users, ArrowRight } from 'lucide-react';
import { useRequireAuth } from '@/hooks/useAuth';
import type { JDParseOut } from '@/types/api';

export default function ParsePage() {
  const router = useRouter();
  const { loading } = useRequireAuth();
  const [parsedJob, setParsedJob] = useState<JDParseOut | null>(null);

  const handleParseSuccess = (result: JDParseOut) => {
    setParsedJob(result);
  };

  const handleSearchCandidates = () => {
    if (parsedJob) {
      router.push(`/jobs/${parsedJob.job_id}/search`);
    }
  };

  const handleStartOver = () => {
    setParsedJob(null);
  };

  if (loading) {
    return (
      <Layout title="Parse Job Description">
        <div className="animate-pulse">
          <div className="h-96 bg-secondary-200 rounded-lg" />
        </div>
      </Layout>
    );
  }

  return (
    <Layout 
      title="Parse Job Description" 
      description="Extract skills and requirements from job descriptions using AI"
    >
      <div className="max-w-4xl mx-auto space-y-8">
        {!parsedJob ? (
          // Job Description Form
          <JobDescriptionForm onSuccess={handleParseSuccess} />
        ) : (
          // Parsed Results
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
            className="space-y-6"
          >
            {/* Success Header */}
            <Card variant="elevated">
              <CardContent className="p-6">
                <div className="flex items-center gap-3 mb-4">
                  <div className="w-12 h-12 bg-success-100 rounded-full flex items-center justify-center">
                    <CheckCircle2 className="h-6 w-6 text-success-600" />
                  </div>
                  <div>
                    <h2 className="text-xl font-semibold text-secondary-900">
                      Job Description Parsed Successfully!
                    </h2>
                    <p className="text-secondary-600">
                      We've extracted the key requirements and skills from your job description.
                    </p>
                  </div>
                </div>
                
                <div className="flex items-center gap-2 text-sm text-secondary-600">
                  <span>Confidence Score:</span>
                  <Badge variant="success">
                    {Math.round(parsedJob.confidence_score * 100)}%
                  </Badge>
                </div>
              </CardContent>
            </Card>

            {/* Job Details */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Basic Info */}
              <Card>
                <CardHeader>
                  <CardTitle>Job Details</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div>
                    <label className="text-sm font-medium text-secondary-700">Job Title</label>
                    <p className="text-lg font-semibold text-secondary-900">{parsedJob.title}</p>
                  </div>
                  
                  {parsedJob.company_name && (
                    <div className="flex items-center gap-2">
                      <Building2 className="h-4 w-4 text-secondary-400" />
                      <span className="text-secondary-700">{parsedJob.company_name}</span>
                    </div>
                  )}
                  
                  {parsedJob.location && (
                    <div className="flex items-center gap-2">
                      <MapPin className="h-4 w-4 text-secondary-400" />
                      <span className="text-secondary-700">{parsedJob.location}</span>
                      {parsedJob.remote_ok && (
                        <Badge variant="success" size="sm">Remote OK</Badge>
                      )}
                    </div>
                  )}
                  
                  {parsedJob.experience_level && (
                    <div>
                      <label className="text-sm font-medium text-secondary-700">Experience Level</label>
                      <Badge variant="primary" className="mt-1">
                        {parsedJob.experience_level.charAt(0).toUpperCase() + parsedJob.experience_level.slice(1)}
                      </Badge>
                    </div>
                  )}
                </CardContent>
              </Card>

              {/* Skills Overview */}
              <Card>
                <CardHeader>
                  <CardTitle>Skills Overview</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid grid-cols-3 gap-4 text-center">
                    <div>
                      <div className="text-2xl font-bold text-primary-600">
                        {parsedJob.skills.length}
                      </div>
                      <div className="text-xs text-secondary-500">Total Skills</div>
                    </div>
                    <div>
                      <div className="text-2xl font-bold text-success-600">
                        {parsedJob.must_have.length}
                      </div>
                      <div className="text-xs text-secondary-500">Must Have</div>
                    </div>
                    <div>
                      <div className="text-2xl font-bold text-warning-600">
                        {parsedJob.nice_to_have.length}
                      </div>
                      <div className="text-xs text-secondary-500">Nice to Have</div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Skills Breakdown */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Must Have Skills */}
              <Card>
                <CardHeader>
                  <CardTitle className="text-success-700">Must-Have Skills</CardTitle>
                </CardHeader>
                <CardContent>
                  {parsedJob.must_have.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                      {parsedJob.must_have.map((skill, index) => (
                        <Badge key={index} variant="success" size="md">
                          {skill}
                        </Badge>
                      ))}
                    </div>
                  ) : (
                    <p className="text-secondary-500 italic">No must-have skills identified</p>
                  )}
                </CardContent>
              </Card>

              {/* Nice to Have Skills */}
              <Card>
                <CardHeader>
                  <CardTitle className="text-warning-700">Nice-to-Have Skills</CardTitle>
                </CardHeader>
                <CardContent>
                  {parsedJob.nice_to_have.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                      {parsedJob.nice_to_have.map((skill, index) => (
                        <Badge key={index} variant="warning" size="md">
                          {skill}
                        </Badge>
                      ))}
                    </div>
                  ) : (
                    <p className="text-secondary-500 italic">No nice-to-have skills identified</p>
                  )}
                </CardContent>
              </Card>
            </div>

            {/* All Skills */}
            <Card>
              <CardHeader>
                <CardTitle>All Detected Skills</CardTitle>
              </CardHeader>
              <CardContent>
                {parsedJob.skills.length > 0 ? (
                  <div className="flex flex-wrap gap-2">
                    {parsedJob.skills.map((skill, index) => (
                      <Badge key={index} variant="outline" size="md">
                        {skill}
                      </Badge>
                    ))}
                  </div>
                ) : (
                  <p className="text-secondary-500 italic">No skills detected</p>
                )}
              </CardContent>
            </Card>

            {/* Action Buttons */}
            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <Button
                variant="outline"
                onClick={handleStartOver}
                size="lg"
              >
                Parse Another Job
              </Button>
              
              <Button
                onClick={handleSearchCandidates}
                leftIcon={<Users className="h-5 w-5" />}
                rightIcon={<ArrowRight className="h-5 w-5" />}
                size="lg"
              >
                Search for Candidates
              </Button>
            </div>
          </motion.div>
        )}
      </div>
    </Layout>
  );
}