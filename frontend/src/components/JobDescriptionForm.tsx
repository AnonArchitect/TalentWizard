/**
 * JobDescriptionForm component for parsing job descriptions.
 * Allows users to input job descriptions and extract requirements.
 */

import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { motion } from 'framer-motion';
import { FileText, Sparkles, Building2, MapPin } from 'lucide-react';
import Card, { CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import Button from '@/components/ui/Button';
import Input from '@/components/ui/Input';
import { toast } from 'react-hot-toast';
import { api } from '@/lib/api-client';
import type { JDParseOut } from '@/types/api';

// Form validation schema
const jobDescriptionSchema = z.object({
  job_description: z
    .string()
    .min(50, 'Job description must be at least 50 characters long')
    .max(10000, 'Job description must be less than 10,000 characters'),
  company_override: z.string().optional(),
  location_override: z.string().optional(),
});

type JobDescriptionFormData = z.infer<typeof jobDescriptionSchema>;

interface JobDescriptionFormProps {
  onSuccess: (result: JDParseOut) => void;
  onError?: (error: string) => void;
  initialData?: Partial<JobDescriptionFormData>;
}

const JobDescriptionForm: React.FC<JobDescriptionFormProps> = ({
  onSuccess,
  onError,
  initialData,
}) => {
  const [isSubmitting, setIsSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isValid },
    reset,
  } = useForm<JobDescriptionFormData>({
    resolver: zodResolver(jobDescriptionSchema),
    defaultValues: initialData,
    mode: 'onChange',
  });

  const jobDescriptionValue = watch('job_description', '');
  const wordCount = jobDescriptionValue.trim().split(/\s+/).length;
  const charCount = jobDescriptionValue.length;

  const onSubmit = async (data: JobDescriptionFormData) => {
    setIsSubmitting(true);

    try {
      const result = await api.parseJobDescription({
        job_description: data.job_description,
        company_override: data.company_override || undefined,
        location_override: data.location_override || undefined,
      });

      toast.success('Job description parsed successfully!');
      onSuccess(result);
      reset();
    } catch (error: any) {
      const errorMessage = error.response?.data?.message || 'Failed to parse job description';
      toast.error(errorMessage);
      onError?.(errorMessage);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handlePasteExample = () => {
    const exampleJD = `Senior Full Stack Developer - Remote

TechCorp Inc is looking for a Senior Full Stack Developer to join our growing team. This is a remote-first position based in San Francisco, CA.

We're building the next generation of AI-powered applications using modern technologies.

Required Skills:
- 5+ years of experience in full-stack development
- Proficiency in Python and JavaScript/TypeScript
- Experience with React.js and Node.js
- Strong knowledge of PostgreSQL and Redis
- Familiarity with AWS cloud services
- Experience with Docker and Kubernetes

Nice to Have:
- Machine learning and AI experience
- GraphQL API development
- Experience with microservices architecture
- Previous startup experience

What We Offer:
- Competitive salary and equity
- Comprehensive health benefits
- Flexible working hours
- Professional development budget`;

    reset({
      job_description: exampleJD,
      company_override: '',
      location_override: '',
    });
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
    >
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <FileText className="h-5 w-5 text-primary-600" />
            Parse Job Description
          </CardTitle>
          <p className="text-sm text-secondary-600">
            Paste your job description below and we'll extract the key requirements, skills, and
            details using AI.
          </p>
        </CardHeader>

        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
            {/* Job Description Textarea */}
            <div>
              <div className="flex items-center justify-between mb-2">
                <label htmlFor="job_description" className="block text-sm font-medium text-secondary-700">
                  Job Description *
                </label>
                <div className="flex items-center gap-4 text-xs text-secondary-500">
                  <span>{wordCount} words</span>
                  <span>{charCount}/10,000 characters</span>
                </div>
              </div>
              
              <div className="relative">
                <textarea
                  id="job_description"
                  {...register('job_description')}
                  rows={12}
                  className="w-full px-3 py-2 text-sm border border-secondary-300 rounded-md shadow-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 resize-none"
                  placeholder="Paste the complete job description here..."
                />
                
                {/* Character count indicator */}
                <div className="absolute bottom-2 right-2">
                  <div
                    className={`text-xs px-2 py-1 rounded ${
                      charCount > 9500
                        ? 'bg-error-100 text-error-600'
                        : charCount > 8000
                        ? 'bg-warning-100 text-warning-600'
                        : 'bg-secondary-100 text-secondary-600'
                    }`}
                  >
                    {charCount}/10,000
                  </div>
                </div>
              </div>
              
              {errors.job_description && (
                <p className="mt-1 text-xs text-error-600">{errors.job_description.message}</p>
              )}
              
              <div className="mt-2">
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={handlePasteExample}
                  className="text-primary-600 hover:text-primary-700"
                >
                  <Sparkles className="h-4 w-4 mr-1" />
                  Use Example Job Description
                </Button>
              </div>
            </div>

            {/* Optional Override Fields */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Input
                {...register('company_override')}
                label="Company Name (Optional)"
                placeholder="Override detected company name"
                leftIcon={<Building2 className="h-4 w-4 text-secondary-400" />}
                error={errors.company_override?.message}
              />
              
              <Input
                {...register('location_override')}
                label="Location (Optional)"
                placeholder="Override detected location"
                leftIcon={<MapPin className="h-4 w-4 text-secondary-400" />}
                error={errors.location_override?.message}
              />
            </div>

            {/* Submit Button */}
            <div className="flex justify-end">
              <Button
                type="submit"
                loading={isSubmitting}
                disabled={!isValid || isSubmitting}
                leftIcon={<Sparkles className="h-4 w-4" />}
                size="lg"
              >
                {isSubmitting ? 'Parsing Job Description...' : 'Parse Job Description'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </motion.div>
  );
};

export default JobDescriptionForm;