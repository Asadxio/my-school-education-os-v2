import { NextResponse } from 'next/server';

function capitalize(str: string) {
  return str.charAt(0).toUpperCase() + str.slice(1);
}

export function generateStaticParams() {
  return [
    { role: 'admin' },
    { role: 'teacher' },
    { role: 'student' },
    { role: 'parent' },
    { role: 'schoolowner' },
    { role: 'principal' },
    { role: 'superadmin' },
  ];
}

export async function GET(
  request: Request,
  { params }: { params: { role: string } }
) {
  const page = 1;
  const role = params.role || 'user';

  const items = Array.from({ length: 10 }).map((_, i) => ({
    id: `${role}-${(page - 1) * 10 + i + 1}`,
    name: `${capitalize(role)} Item ${(page - 1) * 10 + i + 1}`,
    status: i % 2 === 0 ? 'Active' : 'Inactive',
    createdAt: new Date().toISOString(),
  }));

  return NextResponse.json({
    items,
    page,
    totalPages: 5,
    totalItems: 50
  });
}
