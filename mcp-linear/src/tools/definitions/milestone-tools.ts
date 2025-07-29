import { MCPToolDefinition } from '../../types.js';

// Tool definitions for project milestone management

/**
 * Tool for getting project milestones
 */
export const getMilestonesTool: MCPToolDefinition = {
  name: 'linear_getMilestones',
  description: 'Get a list of project milestones from Linear',
  input_schema: {
    type: 'object',
    properties: {
      projectId: {
        type: 'string',
        description: 'Filter milestones by project ID',
      },
      includeArchived: {
        type: 'boolean',
        description: 'Whether to include archived milestones',
        default: false,
      },
    },
  },
  output_schema: {
    type: 'array',
    items: {
      type: 'object',
    },
  },
};

/**
 * Tool for getting a specific milestone by ID
 */
export const getMilestoneByIdTool: MCPToolDefinition = {
  name: 'linear_getMilestoneById',
  description: 'Get details of a specific project milestone',
  input_schema: {
    type: 'object',
    properties: {
      id: {
        type: 'string',
        description: 'The ID of the milestone',
      },
    },
    required: ['id'],
  },
  output_schema: {
    type: 'object',
  },
};

/**
 * Tool for creating a project milestone
 */
export const createMilestoneTool: MCPToolDefinition = {
  name: 'linear_createMilestone',
  description: 'Create a new project milestone in Linear',
  input_schema: {
    type: 'object',
    properties: {
      name: {
        type: 'string',
        description: 'The name of the milestone',
      },
      projectId: {
        type: 'string',
        description: 'The ID of the project this milestone belongs to',
      },
      description: {
        type: 'string',
        description: 'Description of the milestone',
      },
      targetDate: {
        type: 'string',
        description: 'Target date for the milestone (ISO 8601 format)',
      },
      sortOrder: {
        type: 'number',
        description: 'The sort order of the milestone',
      },
    },
    required: ['name', 'projectId'],
  },
  output_schema: {
    type: 'object',
  },
};

/**
 * Tool for updating a project milestone
 */
export const updateMilestoneTool: MCPToolDefinition = {
  name: 'linear_updateMilestone',
  description: 'Update an existing project milestone in Linear',
  input_schema: {
    type: 'object',
    properties: {
      id: {
        type: 'string',
        description: 'The ID of the milestone to update',
      },
      name: {
        type: 'string',
        description: 'The new name of the milestone',
      },
      description: {
        type: 'string',
        description: 'New description of the milestone',
      },
      targetDate: {
        type: 'string',
        description: 'New target date for the milestone (ISO 8601 format)',
      },
      sortOrder: {
        type: 'number',
        description: 'New sort order of the milestone',
      },
    },
    required: ['id'],
  },
  output_schema: {
    type: 'object',
  },
};

/**
 * Tool for deleting a project milestone
 */
export const deleteMilestoneTool: MCPToolDefinition = {
  name: 'linear_deleteMilestone',
  description: 'Delete a project milestone from Linear',
  input_schema: {
    type: 'object',
    properties: {
      id: {
        type: 'string',
        description: 'The ID of the milestone to delete',
      },
    },
    required: ['id'],
  },
  output_schema: {
    type: 'object',
  },
};

/**
 * Tool for getting issues in a milestone
 */
export const getMilestoneIssuesTool: MCPToolDefinition = {
  name: 'linear_getMilestoneIssues',
  description: 'Get all issues associated with a project milestone',
  input_schema: {
    type: 'object',
    properties: {
      milestoneId: {
        type: 'string',
        description: 'The ID of the milestone',
      },
      includeArchived: {
        type: 'boolean',
        description: 'Whether to include archived issues',
        default: false,
      },
    },
    required: ['milestoneId'],
  },
  output_schema: {
    type: 'array',
    items: {
      type: 'object',
    },
  },
};

/**
 * Tool for adding an issue to a milestone
 */
export const addIssueToMilestoneTool: MCPToolDefinition = {
  name: 'linear_addIssueToMilestone',
  description: 'Add an issue to a project milestone',
  input_schema: {
    type: 'object',
    properties: {
      issueId: {
        type: 'string',
        description: 'The ID of the issue to add',
      },
      milestoneId: {
        type: 'string',
        description: 'The ID of the milestone',
      },
    },
    required: ['issueId', 'milestoneId'],
  },
  output_schema: {
    type: 'object',
  },
};

/**
 * Tool for removing an issue from a milestone
 */
export const removeIssueFromMilestoneTool: MCPToolDefinition = {
  name: 'linear_removeIssueFromMilestone',
  description: 'Remove an issue from a project milestone',
  input_schema: {
    type: 'object',
    properties: {
      issueId: {
        type: 'string',
        description: 'The ID of the issue to remove',
      },
    },
    required: ['issueId'],
  },
  output_schema: {
    type: 'object',
  },
};

/**
 * Tool for getting project milestones for a specific project
 */
export const getProjectMilestonesTool: MCPToolDefinition = {
  name: 'linear_getProjectMilestones',
  description: 'Get all milestones for a specific project',
  input_schema: {
    type: 'object',
    properties: {
      projectId: {
        type: 'string',
        description: 'The ID of the project',
      },
      includeArchived: {
        type: 'boolean',
        description: 'Whether to include archived milestones',
        default: false,
      },
    },
    required: ['projectId'],
  },
  output_schema: {
    type: 'array',
    items: {
      type: 'object',
    },
  },
};