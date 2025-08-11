import { 
  Bot, MessageCircle, Brain, Users, Lightbulb, Code,
  Sparkles, Target, BookOpen, Heart
} from 'lucide-react';

export const getAgentTypeIcon = (type) => {
  switch (type) {
    case 'conversational':
      return MessageCircle;
    case 'analytical':
      return Brain;
    case 'collaborative':
      return Users;
    case 'creative':
      return Lightbulb;
    case 'technical':
      return Code;
    default:
      return Bot;
  }
};

export const getAgentPersonalityIcon = (agent) => {
  // Assign personality icons based on agent characteristics
  if (agent.name.toLowerCase().includes('creative')) return Sparkles;
  if (agent.name.toLowerCase().includes('analyst')) return Target;
  if (agent.name.toLowerCase().includes('writer')) return BookOpen;
  if (agent.name.toLowerCase().includes('code')) return Code;
  return Heart;
};