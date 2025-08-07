/**
 * CandidateCard component for displaying candidate information.
 * Shows candidate profile, skills, scores, and action buttons.
 */

import React from 'react';
import { motion } from 'framer-motion';
import {
  MapPin,
  Mail,
  Star,
  Github,
  ExternalLink,
  MessageSquare,
  Heart,
  HeartHandshake,
} from 'lucide-react';
import Card, { CardContent, CardFooter } from '@/components/ui/Card';
import Button from '@/components/ui/Button';
import Badge from '@/components/ui/Badge';
import type { CandidateProfile } from '@/types/api';

interface CandidateCardProps {
  candidate: CandidateProfile;
  onShortlist: (candidateId: string) => void;
  onGenerateMessage: (candidateId: string) => void;
  onViewProfile: (candidateId: string) => void;
  isShortlisted: boolean;
  isGeneratingMessage: boolean;
}

const CandidateCard: React.FC<CandidateCardProps> = ({
  candidate,
  onShortlist,
  onGenerateMessage,
  onViewProfile,
  isShortlisted,
  isGeneratingMessage,
}) => {
  // Get platform icons and colors
  const getPlatformInfo = (platform: string) => {
    const platformMap = {
      github: { icon: Github, color: 'text-gray-800', bg: 'bg-gray-100' },
      stackoverflow: { icon: ExternalLink, color: 'text-orange-600', bg: 'bg-orange-100' },
      kaggle: { icon: ExternalLink, color: 'text-blue-600', bg: 'bg-blue-100' },
      xray: { icon: ExternalLink, color: 'text-purple-600', bg: 'bg-purple-100' },
    };
    return platformMap[platform as keyof typeof platformMap] || {
      icon: ExternalLink,
      color: 'text-gray-600',
      bg: 'bg-gray-100',
    };
  };

  // Format score with color coding
  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-success-600';
    if (score >= 60) return 'text-warning-600';
    return 'text-error-600';
  };

  // Get top skills to display
  const topSkills = candidate.skill_matches.slice(0, 4);
  const remainingSkillsCount = Math.max(0, candidate.skill_matches.length - 4);

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      whileHover={{ y: -2 }}
    >
      <Card hover className="h-full">
        <CardContent className="p-6">
          {/* Header */}
          <div className="flex items-start justify-between mb-4">
            <div className="flex-1">
              <div className="flex items-center gap-2 mb-1">
                <h3 className="text-lg font-semibold text-secondary-900 truncate">
                  {candidate.name}
                </h3>
                {isShortlisted && (
                  <HeartHandshake className="h-5 w-5 text-error-500 flex-shrink-0" />
                )}
              </div>
              
              {candidate.headline && (
                <p className="text-sm text-secondary-600 line-clamp-2 mb-2">
                  {candidate.headline}
                </p>
              )}
              
              <div className="flex items-center gap-4 text-xs text-secondary-500">
                {candidate.location && (
                  <div className="flex items-center gap-1">
                    <MapPin className="h-3 w-3" />
                    <span>{candidate.location}</span>
                  </div>
                )}
                {candidate.email && (
                  <div className="flex items-center gap-1">
                    <Mail className="h-3 w-3" />
                    <span className="truncate max-w-[120px]">{candidate.email}</span>
                  </div>
                )}
              </div>
            </div>

            {/* Score */}
            <div className="text-right ml-4">
              <div className={`text-2xl font-bold ${getScoreColor(candidate.score)}`}>
                {Math.round(candidate.score)}
              </div>
              <div className="flex items-center gap-1 text-xs text-secondary-500">
                <Star className="h-3 w-3" />
                <span>Score</span>
              </div>
            </div>
          </div>

          {/* Skills */}
          <div className="mb-4">
            <div className="flex flex-wrap gap-1">
              {topSkills.map((skill, index) => (
                <Badge key={index} variant="primary" size="sm">
                  {skill}
                </Badge>
              ))}
              {remainingSkillsCount > 0 && (
                <Badge variant="outline" size="sm">
                  +{remainingSkillsCount} more
                </Badge>
              )}
            </div>
          </div>

          {/* Platforms */}
          <div className="mb-4">
            <div className="flex items-center gap-2">
              <span className="text-xs font-medium text-secondary-600">Found on:</span>
              <div className="flex gap-1">
                {candidate.sources.map((platform, index) => {
                  const { icon: Icon, color, bg } = getPlatformInfo(platform);
                  return (
                    <div
                      key={index}
                      className={`inline-flex items-center justify-center w-6 h-6 rounded-full ${bg}`}
                      title={platform.charAt(0).toUpperCase() + platform.slice(1)}
                    >
                      <Icon className={`h-3 w-3 ${color}`} />
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Stats */}
          {candidate.extra_data && Object.keys(candidate.extra_data).length > 0 && (
            <div className="grid grid-cols-2 gap-4 text-xs">
              {candidate.sources.includes('github') && candidate.extra_data.github && (
                <div>
                  <div className="text-secondary-500">GitHub</div>
                  <div className="font-medium text-secondary-700">
                    {candidate.extra_data.github.public_repos || 0} repos •{' '}
                    {candidate.extra_data.github.followers || 0} followers
                  </div>
                </div>
              )}
              
              {candidate.sources.includes('stackoverflow') && candidate.extra_data.stackoverflow && (
                <div>
                  <div className="text-secondary-500">Stack Overflow</div>
                  <div className="font-medium text-secondary-700">
                    {candidate.extra_data.stackoverflow.reputation || 0} reputation
                  </div>
                </div>
              )}
              
              {candidate.sources.includes('kaggle') && candidate.extra_data.kaggle && (
                <div>
                  <div className="text-secondary-500">Kaggle</div>
                  <div className="font-medium text-secondary-700">
                    {candidate.extra_data.kaggle.tier || 'Contributor'} tier
                  </div>
                </div>
              )}
            </div>
          )}
        </CardContent>

        <CardFooter className="px-6 py-4 bg-secondary-50 rounded-b-lg">
          <div className="flex gap-2 w-full">
            <Button
              variant="outline"
              size="sm"
              onClick={() => onViewProfile(candidate.id)}
              leftIcon={<ExternalLink className="h-4 w-4" />}
              className="flex-1"
            >
              View Profile
            </Button>
            
            <Button
              variant={isShortlisted ? 'secondary' : 'outline'}
              size="sm"
              onClick={() => onShortlist(candidate.id)}
              leftIcon={<Heart className={`h-4 w-4 ${isShortlisted ? 'fill-current' : ''}`} />}
              className="flex-1"
            >
              {isShortlisted ? 'Shortlisted' : 'Shortlist'}
            </Button>
            
            <Button
              variant="primary"
              size="sm"
              onClick={() => onGenerateMessage(candidate.id)}
              leftIcon={<MessageSquare className="h-4 w-4" />}
              loading={isGeneratingMessage}
              className="flex-1"
            >
              Message
            </Button>
          </div>
        </CardFooter>
      </Card>
    </motion.div>
  );
};

export default CandidateCard;