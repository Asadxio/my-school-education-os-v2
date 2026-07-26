/**
 * Plugin Registry & Manifest Contracts
 */

export interface PluginManifest {
  id: string;
  name: string;
  version: string;
  author: string;
  description: string;
  compatible_api_version: string;
  permissions_required: string[];
}

export interface PluginRegistryInterface {
  register(manifest: PluginManifest): void;
  getPlugin(id: string): PluginManifest | undefined;
  listPlugins(): PluginManifest[];
}
