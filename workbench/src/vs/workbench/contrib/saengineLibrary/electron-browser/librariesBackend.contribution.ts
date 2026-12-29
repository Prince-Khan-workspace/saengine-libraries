/*---------------------------------------------------------------------------------------------
 *  Copyright (c) SAEngine contributors. All rights reserved.
 *  Licensed under the AGPL-3.0-only license. See LICENSE in the repository root for license information.
 *--------------------------------------------------------------------------------------------*/

import { CommandsRegistry } from '../../../../platform/commands/common/commands.js';
import { IFemSolverService } from '../../../../platform/saengine/common/femSolver.js';
import { ISaengineProjectService } from '../../../services/saengineProject/common/saengineProject.js';
import { resolvePython } from '../../saengineProject/electron-browser/pythonRuntime.js';

/**
 * Properties, interaction diagrams, moment-curvature and M-M contour of a designed section (the
 * Section Designer's text) with the Python models; the project's materials and code pack apply. Internal: the Section
 * Designer calls it by id.
 */
CommandsRegistry.registerCommand('saengine.section.analyse', async (accessor, text: string, options?: {
	capacity?: boolean;
	surface?: boolean;
	/** Moment-curvature: axial force [N, compression positive], neutral-axis angle [rad]. */
	momentCurvature?: { axial: number; theta: number; tension?: boolean; steelLimit?: number };
	/** Axial force [N] of the M-M contour. */
	contourAt?: number;
}) => {
	const python = resolvePython(accessor);
	const projectRoot = accessor.get(ISaengineProjectService).project?.root.fsPath;
	return accessor.get(IFemSolverService).engine(python, 'section/analyse', {
		text, projectRoot, capacity: options?.capacity ?? true, surface: options?.surface ?? false,
		momentCurvature: options?.momentCurvature, contourAt: options?.contourAt,
	});
});
