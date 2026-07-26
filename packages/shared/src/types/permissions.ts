/**
 * Permission Foundation Placeholders (Roles, Permissions, Scopes, Policies, Inheritance)
 */

export interface Permission {
  id: string;
  code: string;
  description: string;
}

export interface Scope {
  id: string;
  name: string;
  resource_type: string;
}

export interface Policy {
  id: string;
  effect: 'ALLOW' | 'DENY';
  permissions: string[];
  scopes: string[];
}

export interface Role {
  id: string;
  name: string;
  parent_role_id: string | null;
  policies: Policy[];
}
