export const getConversationPreview = (session, agent) => {
  // In a real app, this would fetch the last message
  // For now, we'll generate a helpful preview based on session data
  if (!agent) return "Continue conversation...";
  
  const messageCount = session.message_count || 0;
  if (messageCount === 0) return "Start your conversation";
  if (messageCount === 1) return "Waiting for your response...";
  
  // Generate contextual preview based on agent type
  switch (agent.agent_type) {
    case 'analytical':
      return "Data analysis in progress...";
    case 'creative':
      return "Exploring creative ideas...";
    case 'technical':
      return "Working on technical solution...";
    default:
      return `${messageCount} messages exchanged`;
  }
};