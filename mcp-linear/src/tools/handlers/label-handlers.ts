import {
  isCreateLabelArgs,
  isUpdateLabelArgs,
  isDeleteLabelArgs,
  isGetTeamLabelsArgs,
} from '../type-guards.js';
import { LinearService } from '../../services/linear-service.js';
import { logError } from '../../utils/config.js';

/**
 * Handler for creating a label
 */
export function handleCreateLabel(linearService: LinearService) {
  return async (args: unknown) => {
    try {
      if (!isCreateLabelArgs(args)) {
        throw new Error('Invalid arguments for createLabel');
      }

      return await linearService.createLabel(args);
    } catch (error) {
      logError('Error creating label', error);
      throw error;
    }
  };
}

/**
 * Handler for updating a label
 */
export function handleUpdateLabel(linearService: LinearService) {
  return async (args: unknown) => {
    try {
      if (!isUpdateLabelArgs(args)) {
        throw new Error('Invalid arguments for updateLabel');
      }

      return await linearService.updateLabel(args);
    } catch (error) {
      logError('Error updating label', error);
      throw error;
    }
  };
}

/**
 * Handler for deleting a label
 */
export function handleDeleteLabel(linearService: LinearService) {
  return async (args: unknown) => {
    try {
      if (!isDeleteLabelArgs(args)) {
        throw new Error('Invalid arguments for deleteLabel');
      }

      return await linearService.deleteLabel(args.id);
    } catch (error) {
      logError('Error deleting label', error);
      throw error;
    }
  };
}

/**
 * Handler for getting team labels
 */
export function handleGetTeamLabels(linearService: LinearService) {
  return async (args: unknown) => {
    try {
      if (!isGetTeamLabelsArgs(args)) {
        throw new Error('Invalid arguments for getTeamLabels');
      }

      return await linearService.getTeamLabels(args);
    } catch (error) {
      logError('Error getting team labels', error);
      throw error;
    }
  };
}