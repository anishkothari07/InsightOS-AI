import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';
import { Card, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Modal } from '../components/ui/Modal';
import {
  Users as UsersIcon,
  Plus,
  Trash2,
  Edit2,
  AlertTriangle,
  RefreshCw,
  CheckCircle,
  Search,
  ChevronLeft,
  ChevronRight
} from 'lucide-react';

interface UserItem {
  id: number;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export const Users: React.FC = () => {
  const { user: currentUser } = useAuth();
  
  const [users, setUsers] = useState<UserItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Pagination & Search States
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [pageSize] = useState(10);
  const [total, setTotal] = useState(0);

  // Modal setups
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingUser, setEditingUser] = useState<UserItem | null>(null);

  // Form setups
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [role, setRole] = useState('viewer');
  const [password, setPassword] = useState('');
  const [isActive, setIsActive] = useState(true);

  const fetchUsers = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const params: any = {
        page,
        page_size: pageSize
      };
      if (search) params.search = search;

      const res = await api.get('/users', { params });
      setUsers(res.data.items || []);
      setTotal(res.data.total || 0);
    } catch (err: any) {
      console.error(err);
      setError('Could not fetch user directory. Verify roles authority.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchUsers();
  }, [page]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    fetchUsers();
  };

  const handleOpenAdd = () => {
    setEditingUser(null);
    setEmail('');
    setFullName('');
    setRole('viewer');
    setPassword('');
    setIsActive(true);
    setIsModalOpen(true);
  };

  const handleOpenEdit = (user: UserItem) => {
    setEditingUser(user);
    setEmail(user.email);
    setFullName(user.full_name || '');
    setRole(user.role);
    setPassword('');
    setIsActive(user.is_active);
    setIsModalOpen(true);
  };

  const handleSaveUser = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !fullName) return;

    try {
      if (editingUser) {
        const payload: any = {
          email,
          full_name: fullName,
          role,
          is_active: isActive
        };
        if (password) payload.password = password;
        
        await api.put(`/users/${editingUser.id}`, payload);
        setSuccess('User details updated successfully.');
      } else {
        if (!password) {
          setError('Password is required for new accounts.');
          return;
        }
        await api.post('/users', {
          email,
          full_name: fullName,
          role,
          password,
          is_active: true
        });
        setSuccess('New user registered successfully.');
      }
      setIsModalOpen(false);
      fetchUsers();
      setTimeout(() => setSuccess(null), 3000);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to save user record.');
    }
  };

  const handleDeleteUser = async (id: number) => {
    if (id === currentUser?.id) {
      alert('You cannot delete your own active session.');
      return;
    }
    if (!confirm('Are you sure you want to delete this user profile?')) return;

    try {
      await api.delete(`/users/${id}`);
      setSuccess('User removed successfully.');
      fetchUsers();
      setTimeout(() => setSuccess(null), 3000);
    } catch (err: any) {
      setError('Could not delete user.');
    }
  };

  const getRoleBadge = (role: string) => {
    switch (role) {
      case 'super_admin':
        return <span className="px-2 py-0.5 rounded-full bg-red-500/10 text-red-500 font-bold text-[9px] uppercase">Super Admin</span>;
      case 'org_admin':
        return <span className="px-2 py-0.5 rounded-full bg-brand-500/10 text-brand-500 font-bold text-[9px] uppercase">Org Admin</span>;
      case 'analyst':
        return <span className="px-2 py-0.5 rounded-full bg-purple-500/10 text-purple-500 font-bold text-[9px] uppercase">Analyst</span>;
      default:
        return <span className="px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400 font-bold text-[9px] uppercase">Viewer</span>;
    }
  };

  // Prevent loading if user lacks admin role
  if (currentUser && currentUser.role !== 'org_admin' && currentUser.role !== 'super_admin') {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh] gap-3 text-center max-w-sm mx-auto">
        <AlertTriangle className="w-10 h-10 text-amber-500" />
        <h3 className="font-bold text-slate-800 dark:text-slate-100">Access Denied</h3>
        <p className="text-xs text-slate-400">
          User directories are restricted to Organization Admins. Your active role: <span className="font-bold">{currentUser.role}</span>.
        </p>
      </div>
    );
  }

  const totalPages = Math.ceil(total / pageSize) || 1;

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header sections */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-800 dark:text-slate-100">
            Tenant User Management
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Invite colleagues, modify access clearance limits, or track activity parameters.
          </p>
        </div>
        
        <div className="flex gap-2">
          <Button onClick={handleOpenAdd} className="flex items-center gap-1 py-1.5 text-xs font-semibold">
            <Plus className="w-4 h-4" />
            Add User
          </Button>
          <Button variant="outline" onClick={fetchUsers} className="flex items-center gap-1 py-1.5 text-xs font-semibold">
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh Directory
          </Button>
        </div>
      </div>

      {/* Message feedback */}
      {success && (
        <div className="flex items-center gap-2.5 p-3.5 bg-emerald-950/20 border border-emerald-500/30 rounded-xl text-emerald-400 text-xs animate-fade-in">
          <CheckCircle className="w-4 h-4 shrink-0" />
          <span>{success}</span>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2.5 p-3.5 bg-red-950/20 border border-red-500/30 rounded-xl text-red-400 text-xs animate-fade-in">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Filter and Search controls */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 p-4 rounded-xl border border-slate-200 dark:border-dark-border/60 bg-white dark:bg-dark-card shadow-sm">
        <form onSubmit={handleSearchSubmit} className="flex items-center gap-2 flex-1 lg:max-w-md">
          <div className="relative flex-1">
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search users by name or email..."
              className="text-input py-1.5 pl-8 text-xs"
            />
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2.5" />
          </div>
          <Button type="submit" className="py-1.5 text-xs">Search</Button>
        </form>
      </div>

      {/* Users table */}
      <Card className="overflow-hidden border-slate-200 dark:border-dark-border/40">
        <div className="mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
          <CardTitle>Organization Member List</CardTitle>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-slate-50 dark:bg-dark-bg text-slate-500 border-b border-slate-100 dark:border-dark-border/40 font-bold">
                <th className="p-3">User info</th>
                <th className="p-3">Email Address</th>
                <th className="p-3">Access Level</th>
                <th className="p-3">Status</th>
                <th className="p-3">Joined Date</th>
                <th className="p-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-dark-border/40">
              {users.map((userItem) => (
                <tr key={userItem.id} className="hover:bg-slate-50/50 dark:hover:bg-dark-bg/30 transition-colors">
                  <td className="p-3 font-semibold text-slate-800 dark:text-slate-200 flex items-center gap-2.5">
                    <div className="w-7 h-7 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 font-bold flex items-center justify-center text-[10px]">
                      {userItem.full_name?.charAt(0) || userItem.email.charAt(0).toUpperCase()}
                    </div>
                    {userItem.full_name}
                    {userItem.id === currentUser?.id && (
                      <span className="text-[9px] bg-slate-100 text-slate-500 px-1 py-0.2 rounded font-medium ml-1">You</span>
                    )}
                  </td>
                  <td className="p-3 text-slate-400">{userItem.email}</td>
                  <td className="p-3">{getRoleBadge(userItem.role)}</td>
                  <td className="p-3">
                    <span className={`inline-block w-2 h-2 rounded-full mr-1 ${
                      userItem.is_active ? 'bg-emerald-500' : 'bg-slate-400'
                    }`}></span>
                    {userItem.is_active ? 'Active' : 'Inactive'}
                  </td>
                  <td className="p-3 text-slate-400">{new Date(userItem.created_at).toLocaleDateString()}</td>
                  <td className="p-3 text-right">
                    <div className="flex justify-end gap-1.5">
                      <button
                        onClick={() => handleOpenEdit(userItem)}
                        className="p-1.5 rounded hover:bg-slate-100 dark:hover:bg-dark-bg text-slate-400 hover:text-slate-700 transition-colors"
                        title="Edit Details"
                      >
                        <Edit2 className="w-4 h-4" />
                      </button>
                      {userItem.id !== currentUser?.id && (
                        <button
                          onClick={() => handleDeleteUser(userItem.id)}
                          className="p-1.5 rounded hover:bg-red-50/50 dark:hover:bg-red-500/10 text-slate-400 hover:text-red-500 transition-colors"
                          title="Remove User"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {users.length === 0 && !isLoading && (
                <tr>
                  <td colSpan={6} className="p-8 text-center text-slate-400">
                    No users matching criteria in active directory.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination bar */}
        <div className="flex justify-between items-center p-3 border-t border-slate-100 dark:border-dark-border/40 text-xs">
          <span className="text-slate-400">
            Showing Page <span className="font-bold text-slate-200">{page}</span> of <span className="font-bold text-slate-200">{totalPages}</span> ({total} users total)
          </span>
          
          <div className="flex gap-2">
            <Button
              variant="outline"
              disabled={page <= 1}
              onClick={() => setPage((prev) => Math.max(1, prev - 1))}
              className="py-1 px-2.5 flex items-center gap-1 text-[11px]"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
              Prev
            </Button>
            <Button
              variant="outline"
              disabled={page >= totalPages}
              onClick={() => setPage((prev) => Math.min(totalPages, prev + 1))}
              className="py-1 px-2.5 flex items-center gap-1 text-[11px]"
            >
              Next
              <ChevronRight className="w-3.5 h-3.5" />
            </Button>
          </div>
        </div>
      </Card>

      {/* Add/Edit User Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title={editingUser ? 'Modify User Profile' : 'Register New Team Member'}
        footer={
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setIsModalOpen(false)} className="text-xs">
              Cancel
            </Button>
            <Button onClick={handleSaveUser} className="text-xs" disabled={!email || !fullName}>
              Save record
            </Button>
          </div>
        }
      >
        <form className="space-y-4 text-xs">
          <div className="space-y-1">
            <label className="font-semibold text-slate-300">Full Name</label>
            <input
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Jane Smith"
              className="w-full px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white"
            />
          </div>

          <div className="space-y-1">
            <label className="font-semibold text-slate-300">Email Address</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="jane@company.com"
              className="w-full px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1">
              <label className="font-semibold text-slate-300">Access Role</label>
              <select
                value={role}
                onChange={(e) => setRole(e.target.value)}
                className="w-full px-3 py-2.5 bg-slate-900 border border-slate-800 rounded-lg text-white"
              >
                <option value="viewer">Viewer (Read Only)</option>
                <option value="analyst">Analyst (Edit DataSources/Dashboards)</option>
                <option value="org_admin">Organization Admin (Full Config)</option>
              </select>
            </div>

            {editingUser && (
              <div className="space-y-1">
                <label className="font-semibold text-slate-300">Account Status</label>
                <select
                  value={isActive ? 'true' : 'false'}
                  onChange={(e) => setIsActive(e.target.value === 'true')}
                  className="w-full px-3 py-2.5 bg-slate-900 border border-slate-800 rounded-lg text-white"
                >
                  <option value="true">Active</option>
                  <option value="false">Deactivated</option>
                </select>
              </div>
            )}
          </div>

          <div className="space-y-1">
            <label className="font-semibold text-slate-300">
              {editingUser ? 'Update Password (leave blank to keep current)' : 'Access Password'}
            </label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder={editingUser ? '••••••••' : 'Minimum 8 characters'}
              className="w-full px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white"
            />
          </div>
        </form>
      </Modal>
    </div>
  );
};
