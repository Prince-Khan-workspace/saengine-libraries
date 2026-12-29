/*---------------------------------------------------------------------------------------------
 *  Copyright (c) SAEngine contributors. All rights reserved.
 *  Licensed under the AGPL-3.0-only license. See LICENSE in the repository root for license information.
 *--------------------------------------------------------------------------------------------*/

import { Codicon } from '../../../../base/common/codicons.js';
import { joinPath } from '../../../../base/common/resources.js';
import { localize, localize2 } from '../../../../nls.js';
import { Action2, MenuId, MenuRegistry, registerAction2 } from '../../../../platform/actions/common/actions.js';
import { SyncDescriptor } from '../../../../platform/instantiation/common/descriptors.js';
import { ServicesAccessor } from '../../../../platform/instantiation/common/instantiation.js';
import { Registry } from '../../../../platform/registry/common/platform.js';
import { EditorPaneDescriptor, IEditorPaneRegistry } from '../../../browser/editor.js';
import { EditorExtensions } from '../../../common/editor.js';
import { IEditorService } from '../../../services/editor/common/editorService.js';
import { MATERIALS_SCHEMA, OBJECTS_SCHEMA } from '../../../services/saengineProject/common/projectLibraries.generated.js';
import { ISaengineProjectService, partById } from '../../../services/saengineProject/common/saengineProject.js';
import { registerRibbonItemHint, RibbonMenus } from '../../saengineRibbon/browser/ribbonRegistry.js';
import { LibraryEditor } from './libraryEditor.js';
import { LibraryEditorInput, LibraryKind } from './libraryEditorInput.js';
import { humanize } from './schemaForm.js';
import './sectionDesigner.contribution.js';
import './libraryDataPanels.contribution.js';
import { addLibraryKinds } from './libraryEditors.contribution.js';

Registry.as<IEditorPaneRegistry>(EditorExtensions.EditorPane).registerEditorPane(
	EditorPaneDescriptor.create(LibraryEditor, LibraryEditorInput.EDITOR_ID, localize('libraryEditor', "SAEngine Library Editor")),
	[new SyncDescriptor(LibraryEditorInput)]
);

addLibraryKinds('materials', 'objects');

// ─────────────────────── Contextual Ribbon Commands (U4) ───────────────────────

async function activeLibraryEditor(accessor: ServicesAccessor, desiredKind?: LibraryKind): Promise<LibraryEditor | undefined> {
	const editorService = accessor.get(IEditorService);
	const project = accessor.get(ISaengineProjectService).project;
	const active = editorService.activeEditorPane;
	if (active instanceof LibraryEditor && (!desiredKind || active.libraryKind === desiredKind)) {
		return active;
	}
	const targetKind = desiredKind ?? 'materials';
	const part = partById(targetKind);
	if (!project || !part?.mainFile) {
		return undefined;
	}
	const pane = await editorService.openEditor({ resource: joinPath(project.root, part.folder, part.mainFile), options: { pinned: true } });
	return pane instanceof LibraryEditor ? pane : undefined;
}

// Library: Add Material Categories, Add Object Kinds, Duplicate, Delete, Stiffness Modifiers, Import/Export
const LibraryAddMaterialSubmenu = MenuId.for('saengine.ribbon.library.addMaterial');
registerRibbonItemHint(LibraryAddMaterialSubmenu.id, { size: 'large' }, RibbonMenus.Library);
MenuRegistry.appendMenuItem(RibbonMenus.Library, {
	submenu: LibraryAddMaterialSubmenu,
	title: localize2('rib.lib.addMaterialSub', "Add Material"),
	icon: Codicon.add,
	group: '1_AddMaterial',
	order: 1,
});
for (const [index, category] of ((MATERIALS_SCHEMA.$defs?.Category?.enum ?? []) as string[]).entries()) {
	registerAction2(class extends Action2 {
		constructor() {
			super({
				id: `saengine.library.addMaterial.${category}`,
				title: localize2('lib.addMatVariant', "Add {0}", humanize(category)),
				icon: Codicon.add,
				menu: { id: LibraryAddMaterialSubmenu, group: '1_variants', order: index + 1 },
			});
		}
		async run(accessor: ServicesAccessor): Promise<void> {
			(await activeLibraryEditor(accessor, 'materials'))?.addByVariant(category);
		}
	});
}

const LibraryAddObjectSubmenu = MenuId.for('saengine.ribbon.library.addObject');
registerRibbonItemHint(LibraryAddObjectSubmenu.id, { size: 'large' }, RibbonMenus.LibraryObjects);
MenuRegistry.appendMenuItem(RibbonMenus.LibraryObjects, {
	submenu: LibraryAddObjectSubmenu,
	title: localize2('rib.lib.addObjectSub', "Add Object Type"),
	icon: Codicon.add,
	group: '1_AddObject',
	order: 1,
});
for (const [index, kind] of ((OBJECTS_SCHEMA.$defs?.Kind?.enum ?? []) as string[]).entries()) {
	registerAction2(class extends Action2 {
		constructor() {
			super({
				id: `saengine.library.addObject.${kind}`,
				title: localize2('lib.addObjVariant', "Add {0}", humanize(kind)),
				icon: Codicon.add,
				menu: { id: LibraryAddObjectSubmenu, group: '1_variants', order: index + 1 },
			});
		}
		async run(accessor: ServicesAccessor): Promise<void> {
			(await activeLibraryEditor(accessor, 'objects'))?.addByVariant(kind);
		}
	});
}

registerAction2(class extends Action2 {
	constructor() {
		super({
			id: 'saengine.library.cmd.duplicate',
			title: localize2('rib.lib.duplicate', "Duplicate"),
			icon: Codicon.copy,
		});
	}
	async run(accessor: ServicesAccessor): Promise<void> {
		(await activeLibraryEditor(accessor))?.duplicateSelected();
	}
});

registerAction2(class extends Action2 {
	constructor() {
		super({
			id: 'saengine.library.cmd.delete',
			title: localize2('rib.lib.delete', "Delete"),
			icon: Codicon.trash,
		});
	}
	async run(accessor: ServicesAccessor): Promise<void> {
		await (await activeLibraryEditor(accessor))?.deleteSelected();
	}
});

registerAction2(class extends Action2 {
	constructor() {
		super({
			id: 'saengine.library.cmd.stiffnessModifiers',
			title: localize2('rib.lib.stiffness', "Stiffness Modifiers"),
			icon: Codicon.settings,
		});
	}
	async run(accessor: ServicesAccessor): Promise<void> {
		(await activeLibraryEditor(accessor, 'objects'))?.focusStiffnessModifiers();
	}
});

registerAction2(class extends Action2 {
	constructor() {
		super({
			id: 'saengine.library.cmd.import',
			title: localize2('rib.lib.import', "Import JSON..."),
			icon: Codicon.cloudDownload,
		});
	}
	async run(accessor: ServicesAccessor): Promise<void> {
		await (await activeLibraryEditor(accessor))?.importLibrary();
	}
});

registerAction2(class extends Action2 {
	constructor() {
		super({
			id: 'saengine.library.cmd.export',
			title: localize2('rib.lib.export', "Export JSON..."),
			icon: Codicon.export,
		});
	}
	async run(accessor: ServicesAccessor): Promise<void> {
		await (await activeLibraryEditor(accessor))?.exportLibrary();
	}
});
