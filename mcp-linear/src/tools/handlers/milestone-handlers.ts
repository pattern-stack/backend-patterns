import {
  isGetMilestonesArgs,
  isGetMilestoneByIdArgs,
  isCreateMilestoneArgs,
  isUpdateMilestoneArgs,
  isDeleteMilestoneArgs,
  isGetMilestoneIssuesArgs,
  isAddIssueToMilestoneArgs,
  isRemoveIssueFromMilestoneArgs,
  isGetProjectMilestonesArgs,
} from '../type-guards.js';
import { LinearService } from '../../services/linear-service.js';
import { logError } from '../../utils/config.js';

/**
 * Handler for getting project milestones
 */
export function handleGetMilestones(linearService: LinearService) {
  return async (args: unknown) => {
    try {
      if (!isGetMilestonesArgs(args)) {
        throw new Error('Invalid arguments for getMilestones');
      }

      return await linearService.getMilestones(args);
    } catch (error) {
      logError('Error getting milestones', error);
      throw error;
    }
  };
}

/**
 * Handler for getting a specific milestone by ID
 */
export function handleGetMilestoneById(linearService: LinearService) {
  return async (args: unknown) => {
    try {
      if (!isGetMilestoneByIdArgs(args)) {
        throw new Error('Invalid arguments for getMilestoneById');
      }

      return await linearService.getMilestoneById(args.id);
    } catch (error) {
      logError('Error getting milestone by ID', error);
      throw error;
    }
  };
}

/**
 * Handler for creating a project milestone
 */
export function handleCreateMilestone(linearService: LinearService) {
  return async (args: unknown) => {
    try {
      if (!isCreateMilestoneArgs(args)) {
        throw new Error('Invalid arguments for createMilestone');
      }

      return await linearService.createMilestone(args);
    } catch (error) {
      logError('Error creating milestone', error);
      throw error;
    }
  };
}

/**
 * Handler for updating a project milestone
 */
export function handleUpdateMilestone(linearService: LinearService) {
  return async (args: unknown) => {
    try {
      if (!isUpdateMilestoneArgs(args)) {
        throw new Error('Invalid arguments for updateMilestone');
      }

      return await linearService.updateMilestone(args);
    } catch (error) {
      logError('Error updating milestone', error);
      throw error;
    }
  };
}

/**
 * Handler for deleting a project milestone
 */
export function handleDeleteMilestone(linearService: LinearService) {
  return async (args: unknown) => {
    try {
      if (!isDeleteMilestoneArgs(args)) {
        throw new Error('Invalid arguments for deleteMilestone');
      }

      return await linearService.deleteMilestone(args.id);
    } catch (error) {
      logError('Error deleting milestone', error);
      throw error;
    }
  };
}

/**
 * Handler for getting issues in a milestone
 */
export function handleGetMilestoneIssues(linearService: LinearService) {
  return async (args: unknown) => {
    try {
      if (!isGetMilestoneIssuesArgs(args)) {
        throw new Error('Invalid arguments for getMilestoneIssues');
      }

      return await linearService.getMilestoneIssues(args);
    } catch (error) {
      logError('Error getting milestone issues', error);
      throw error;
    }
  };
}

/**
 * Handler for adding an issue to a milestone
 */
export function handleAddIssueToMilestone(linearService: LinearService) {
  return async (args: unknown) => {
    try {
      if (!isAddIssueToMilestoneArgs(args)) {
        throw new Error('Invalid arguments for addIssueToMilestone');
      }

      return await linearService.addIssueToMilestone(args);
    } catch (error) {
      logError('Error adding issue to milestone', error);
      throw error;
    }
  };
}

/**
 * Handler for removing an issue from a milestone
 */
export function handleRemoveIssueFromMilestone(linearService: LinearService) {
  return async (args: unknown) => {
    try {
      if (!isRemoveIssueFromMilestoneArgs(args)) {
        throw new Error('Invalid arguments for removeIssueFromMilestone');
      }

      return await linearService.removeIssueFromMilestone(args);
    } catch (error) {
      logError('Error removing issue from milestone', error);
      throw error;
    }
  };
}

/**
 * Handler for getting project milestones for a specific project
 */
export function handleGetProjectMilestones(linearService: LinearService) {
  return async (args: unknown) => {
    try {
      if (!isGetProjectMilestonesArgs(args)) {
        throw new Error('Invalid arguments for getProjectMilestones');
      }

      return await linearService.getProjectMilestones(args);
    } catch (error) {
      logError('Error getting project milestones', error);
      throw error;
    }
  };
}