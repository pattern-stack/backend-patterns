import { MCPToolDefinition } from '../../types.js';

// Tool definitions for label management

/**
 * Tool for creating a label
 */
export const createLabelTool: MCPToolDefinition = {
  name: 'linear_createLabel',
  description: 'Create a new label in Linear',
  input_schema: {
    type: 'object',
    properties: {
      name: {
        type: 'string',
        description: 'The name of the label',
      },
      color: {
        type: 'string',
        description: 'The color of the label (hex color code)',
      },
      description: {
        type: 'string',
        description: 'Description of the label',
      },
      teamId: {
        type: 'string',
        description: 'The ID of the team this label belongs to (optional, creates workspace label if not provided)',
      },
      parentId: {
        type: 'string',
        description: 'The ID of the parent label to create this label under (for label groups)',
      },
    },
    required: ['name'],
  },
  output_schema: {
    type: 'object',
  },
};

/**
 * Tool for updating a label
 */
export const updateLabelTool: MCPToolDefinition = {
  name: 'linear_updateLabel',
  description: 'Update an existing label in Linear',
  input_schema: {
    type: 'object',
    properties: {
      id: {
        type: 'string',
        description: 'The ID of the label to update',
      },
      name: {
        type: 'string',
        description: 'New name for the label',
      },
      color: {
        type: 'string',
        description: 'New color for the label (hex color code)',
      },
      description: {
        type: 'string',
        description: 'New description for the label',
      },
    },
    required: ['id'],
  },
  output_schema: {
    type: 'object',
  },
};

/**
 * Tool for deleting a label
 */
export const deleteLabelTool: MCPToolDefinition = {
  name: 'linear_deleteLabel',
  description: 'Delete a label from Linear',
  input_schema: {
    type: 'object',
    properties: {
      id: {
        type: 'string',
        description: 'The ID of the label to delete',
      },
    },
    required: ['id'],
  },
  output_schema: {
    type: 'object',
  },
};

/**
 * Tool for getting team labels
 */
export const getTeamLabelsTool: MCPToolDefinition = {
  name: 'linear_getTeamLabels',
  description: 'Get all labels for a specific team',
  input_schema: {
    type: 'object',
    properties: {
      teamId: {
        type: 'string',
        description: 'The ID of the team',
      },
      includeWorkspaceLabels: {
        type: 'boolean',
        description: 'Whether to include workspace-level labels',
        default: true,
      },
    },
    required: ['teamId'],
  },
  output_schema: {
    type: 'array',
    items: {
      type: 'object',
    },
  },
};