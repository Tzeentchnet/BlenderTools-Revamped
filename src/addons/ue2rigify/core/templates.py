# Copyright Epic Games, Inc. All Rights Reserved.
"""
Reads and writes the rig templates.

The templates that come with the add-on are never changed. When one of them is edited, a copy is made in the folder of
the user, which is used from then on.
"""

import json
import os
import re
import shutil
import tempfile
import zipfile
import zlib
from pathlib import Path

import bpy

from .. import __package__ as base_package
from ..constants import Modes, NODE_MODES, Template, ToolInfo
from ..settings import tool_tips

# the only files that belong to a template
TEMPLATE_FILES = [
    Template.METARIG_FILE,
    Template.METADATA_FILE,
    *(f'{mode.lower()}_{kind}.json' for mode in NODE_MODES for kind in ('nodes', 'links'))
]
MIGRATED_FILE = '.migrated'

STARTER_METARIGS = {
    'armature_human_metarig_add': 'Human',
    'armature_basic_human_metarig_add': 'Basic Human',
    'armature_basic_quadruped_metarig_add': 'Basic Quadruped',
    'armature_bird_metarig_add': 'Bird',
    'armature_cat_metarig_add': 'Cat',
    'armature_horse_metarig_add': 'Horse',
    'armature_shark_metarig_add': 'Shark',
    'armature_wolf_metarig_add': 'Wolf'
}

# Blender doesn't keep the strings of dynamic enum items, so a reference is needed for as long as they are shown
_enum_items = {}


class TemplateError(Exception):
    """
    Raised when a template can't be used.
    """


# ---------------- folders ----------------
def get_user_folder():
    """
    Gets the folder with the templates of the user.

    :return Path: The folder, which doesn't have to exist.
    """
    addon = bpy.context.preferences.addons.get(base_package)
    custom_folder = getattr(addon and addon.preferences, 'custom_rig_template_path', '')
    if custom_folder:
        return Path(bpy.path.abspath(custom_folder))

    try:
        return Path(bpy.utils.extension_path_user(base_package, path='rig_templates'))
    except ValueError:
        # the add-on isn't installed as an extension
        return Path(bpy.utils.user_resource('CONFIG'), ToolInfo.NAME.value, 'rig_templates')


def get_template_names(folder):
    """
    Gets the names of the templates in a folder.

    :param Path folder: A folder.
    :return list[str]: The sorted names.
    """
    try:
        return sorted(path.name for path in Path(folder).iterdir() if path.is_dir() and not path.name.startswith('.'))
    except OSError:
        return []


def find_template(name):
    """
    Finds a template, no matter the case of its name, because that makes no difference on most file systems.

    :param str name: The name of a template.
    :return str: The name as it is on disk, or None if there is no such template.
    """
    for existing_name in get_template_names(Template.BUNDLED_FOLDER) + get_template_names(get_user_folder()):
        if existing_name.lower() == name.lower():
            return existing_name


def is_bundled(name):
    """
    Checks if a template comes with the add-on.

    :param str name: The name of a template.
    :return bool: Whether the template is a part of the add-on.
    """
    return name in get_template_names(Template.BUNDLED_FOLDER)


def is_edited(name):
    """
    Checks if the user has their own version of a template.

    :param str name: The name of a template.
    :return bool: Whether the template is in the folder of the user.
    """
    return name in get_template_names(get_user_folder())


def get_file_path(name, file_name):
    """
    Gets the path to read a file of a template from.

    :param str name: The name of a template.
    :param str file_name: The name of the file.
    :return Path: The path, which doesn't have to exist.
    """
    folder = get_user_folder() / name
    if not folder.is_dir() and is_bundled(name):
        folder = Path(Template.BUNDLED_FOLDER) / name
    return folder / file_name


def write_file(name, file_name, text):
    """
    Writes a file of a template, if its content is different.

    :param str name: The name of a template.
    :param str file_name: The name of the file.
    :param str text: The new content.
    """
    current_path = get_file_path(name, file_name)
    if current_path.is_file() and current_path.read_text(encoding='utf-8') == text:
        return

    folder = get_user_folder() / name
    if not folder.is_dir() and is_bundled(name):
        copy_template(Path(Template.BUNDLED_FOLDER) / name, folder)
    folder.mkdir(parents=True, exist_ok=True)

    # a crash halfway through must not leave a broken file behind
    temporary_path = folder / f'{file_name}.{os.getpid()}.tmp'
    temporary_path.write_text(text, encoding='utf-8', newline='\n')
    os.replace(temporary_path, folder / file_name)


def copy_template(source_folder, target_folder):
    """
    Copies the files of a template.

    :param Path source_folder: The template to copy.
    :param Path target_folder: The new folder of the template.
    """
    Path(target_folder).mkdir(parents=True, exist_ok=True)
    for file_name in TEMPLATE_FILES:
        source_path = Path(source_folder) / file_name
        if source_path.is_file():
            shutil.copyfile(source_path, Path(target_folder) / file_name)


def migrate_templates():
    """
    Copies the templates that were made with older versions, which kept them in the temp folder of the operating system
    and in a folder for the Blender version. The original files are left in place.
    """
    user_folder = get_user_folder()
    if (user_folder / MIGRATED_FILE).exists():
        return

    legacy_folders = [
        user_folder / 'b4_0',
        Path(tempfile.gettempdir(), ToolInfo.NAME.value, 'resources', 'rig_templates', 'b4_0')
    ]
    try:
        for legacy_folder in legacy_folders:
            for name in get_template_names(legacy_folder):
                # older versions reset the templates of the add-on every time, so these can't have any changes
                if (legacy_folder / name / Template.METARIG_FILE).is_file() and not find_template(name):
                    copy_template(legacy_folder / name, user_folder / name)

        user_folder.mkdir(parents=True, exist_ok=True)
        (user_folder / MIGRATED_FILE).touch()
    except OSError as error:
        print(f'UE to Rigify could not copy the templates of an older version: {error}')


# ---------------- content ----------------
def read_json(name, file_name, default=None):
    """
    Reads a data file of a template.

    :param str name: The name of a template.
    :param str file_name: The name of the file.
    :param default: What to return if the template doesn't have the file.
    """
    file_path = get_file_path(name, file_name)
    if not file_path.is_file():
        return default
    try:
        return json.loads(file_path.read_text(encoding='utf-8'))
    except ValueError as error:
        raise TemplateError(f'"{file_path}" is not a valid file: {error}') from error


def write_json(name, file_name, data):
    """
    Writes a data file of a template.

    :param str name: The name of a template.
    :param str file_name: The name of the file.
    :param data: The data to write.
    """
    write_file(name, file_name, json.dumps(data, indent=1))


def get_links(name, mode, reverse=False):
    """
    Gets the links between the bones.

    :param str name: The name of a template.
    :param str mode: The mode that the links are made in.
    :param bool reverse: Whether to swap both sides of the links.
    :return list[dict]: The links, with the keys `from_node`, `from_socket`, `to_node` and `to_socket`.
    """
    links = read_json(name, f'{mode.lower()}_links.json', [])
    if reverse:
        return [{
            'from_node': link['to_node'],
            'from_socket': link['to_socket'],
            'to_node': link['from_node'],
            'to_socket': link['from_socket']
        } for link in links]
    return links


def get_nodes(name, mode):
    """
    Gets the nodes.

    :param str name: The name of a template.
    :param str mode: The mode that the nodes are made in.
    :return list[dict]: The attributes of the nodes.
    """
    return read_json(name, f'{mode.lower()}_nodes.json', [])


def save_nodes_and_links(name, mode, nodes, links):
    """
    Saves the nodes and the links between them.

    :param str name: The name of a template.
    :param str mode: The mode that the nodes are made in.
    :param list[dict] nodes: The attributes of the nodes.
    :param list[dict] links: The links.
    """
    write_json(name, f'{mode.lower()}_nodes.json', nodes)
    write_json(name, f'{mode.lower()}_links.json', links)


# ---------------- managing templates ----------------
def parse_template_name(name):
    """
    Gets a name that can be used for a folder.

    :param str name: Any text.
    :return str: The name of a template.
    """
    return re.sub(r'\W+', '_', name.strip()).strip('_').lower()


def get_name_error(name):
    """
    Checks if a new template can have this name.

    :param str name: The name that the user entered.
    :return str: What is wrong with the name, or an empty string.
    """
    template_name = parse_template_name(name)
    if not template_name:
        return 'Give the new template a name'
    if template_name == Template.CREATE_NEW or find_template(template_name):
        return f'There already is a template named "{template_name}"'
    return ''


def remove_template(name):
    """
    Removes a template of the user. A template of the add-on goes back to its original state.

    :param str name: The name of a template.
    """
    if not is_edited(name):
        raise TemplateError(f'There is no template named "{name}" that can be removed')
    shutil.rmtree(get_user_folder() / name)


def export_template(name, file_path):
    """
    Saves a template to a zip file.

    :param str name: The name of a template.
    :param str file_path: The path of the zip file.
    """
    file_path = Path(file_path).with_suffix('.zip')
    with zipfile.ZipFile(file_path, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for file_name in TEMPLATE_FILES:
            template_path = get_file_path(name, file_name)
            if template_path.is_file():
                zip_file.write(template_path, file_name)


def import_template(file_path):
    """
    Adds a template from a zip file.

    :param str file_path: The path of the zip file.
    :return str: The name of the new template.
    """
    file_path = Path(file_path)
    base_name = parse_template_name(file_path.stem)
    if not base_name:
        raise TemplateError(f'"{file_path.name}" can not be used as the name of a template')

    try:
        with zipfile.ZipFile(file_path) as zip_file:
            # only read the known files, so nothing else ends up on the disk. They can be in a folder with the name of
            # the template
            files = {}
            for zip_info in zip_file.infolist():
                file_name = zip_info.filename.split('/')[-1]
                if file_name in TEMPLATE_FILES and zip_info.filename.count('/') < 2 and file_name not in files:
                    files[file_name] = zip_file.read(zip_info).decode('utf-8')
    except (OSError, UnicodeDecodeError, zipfile.BadZipFile) as error:
        raise TemplateError(f'"{file_path}" could not be read: {error}') from error

    if Template.METARIG_FILE not in files:
        raise TemplateError(f'"{file_path.name}" is not a rig template, because it has no {Template.METARIG_FILE}')

    # never replace a template that already exists
    name = base_name
    number = 1
    while name == Template.CREATE_NEW or find_template(name):
        number += 1
        name = f'{base_name}_{number}'

    for file_name, text in files.items():
        write_file(name, file_name, text)
    return name


# ---------------- enum items ----------------
def get_title(name):
    """
    Gets the name to show to the user.

    :param str name: The name of a template.
    :return str: The title.
    """
    return ' '.join(word if word.isupper() else word.capitalize() for word in name.split('_'))


def get_rig_template_items(self=None, context=None):
    """
    Gets the enum items for all templates.

    :return list[tuple]: The enum items.
    """
    names = [Template.DEFAULT_MALE_TEMPLATE, Template.DEFAULT_FEMALE_TEMPLATE]
    for name in get_template_names(Template.BUNDLED_FOLDER) + get_template_names(get_user_folder()):
        if name not in names and (is_bundled(name) or get_file_path(name, Template.METARIG_FILE).is_file()):
            names.append(name)

    items = []
    for index, name in enumerate(names):
        title = get_title(name)
        # Blender saves the number, so it can't depend on which other templates there are
        number = index if index < 2 else 1000 + (zlib.crc32(name.encode()) & 0x3fffffff)
        tool_tip = tool_tips.template_tool_tip.format(template_name=title)
        items.append((name, title, tool_tip, 'OUTLINER_OB_ARMATURE', number))
    _enum_items['rig_templates'] = items
    return items


def get_selectable_template_items(self=None, context=None):
    """
    Gets the enum items for all templates, and the one to create a new template.

    :return list[tuple]: The enum items.
    """
    items = get_rig_template_items() + [
        (Template.CREATE_NEW, 'Create New', tool_tips.create_template_tool_tip, 'ADD', 2)
    ]
    _enum_items['selectable_templates'] = items
    return items


def get_starter_metarig_items(self=None, context=None):
    """
    Gets the enum items for everything that a new metarig can be made from.

    :return list[tuple]: The enum items.
    """
    items = [
        (identifier, label, tool_tips.starter_metarig_tool_tip, 'OUTLINER_OB_ARMATURE', 100 + index)
        for index, (identifier, label) in enumerate(STARTER_METARIGS.items())
    ] + get_rig_template_items()
    _enum_items['starter_metarigs'] = items
    return items


def get_mode_items(self=None, context=None):
    """
    Gets the enum items for the modes that can be used with the selected template.

    :return list[tuple]: The enum items.
    """
    items = [
        (Modes.SOURCE.name, Modes.SOURCE.value, tool_tips.source_mode_tool_tip, 'USER', 0),
        (Modes.METARIG.name, Modes.METARIG.value, tool_tips.metarig_mode_tool_tip, 'CON_ARMATURE', 1),
        (Modes.FK_TO_SOURCE.name, Modes.FK_TO_SOURCE.value, tool_tips.fk_to_source_mode_tool_tip, 'BACK', 2),
        (
            Modes.SOURCE_TO_DEFORM.name,
            Modes.SOURCE_TO_DEFORM.value,
            tool_tips.source_to_deform_mode_tool_tip,
            'FORWARD',
            3
        ),
        (Modes.CONTROL.name, Modes.CONTROL.value, tool_tips.control_mode_tool_tip, 'ARMATURE_DATA', 4)
    ]

    # the other modes need a metarig
    properties = self or bpy.context.scene.ue2rigify
    if not get_file_path(properties.selected_rig_template, Template.METARIG_FILE).is_file():
        items = items[:2]
    _enum_items['modes'] = items
    return items
