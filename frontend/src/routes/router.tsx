import { lazy, Suspense, type ComponentType, type ReactElement } from 'react'
import { createBrowserRouter, Navigate } from 'react-router-dom'
import { AppLayout } from '../layouts/AppLayout'
import { ProtectedRoute } from './ProtectedRoute'

function lazyNamed(
  loader: () => Promise<Record<string, ComponentType>>,
) {
  return lazy(async () => {
    const module = await loader()
    const Component = Object.values(module).find(
      (value): value is ComponentType => typeof value === 'function',
    )
    if (!Component) throw new Error('Lazy route module did not export a component')
    return { default: Component }
  })
}

const LoginPage = lazyNamed(() => import('../pages/LoginPage').then((m) => ({ LoginPage: m.LoginPage })))
const RegisterPage = lazyNamed(() => import('../pages/RegisterPage').then((m) => ({ RegisterPage: m.RegisterPage })))
const ForgotPasswordPage = lazyNamed(() => import('../pages/ForgotPasswordPage').then((m) => ({ ForgotPasswordPage: m.ForgotPasswordPage })))
const ResetPasswordPage = lazyNamed(() => import('../pages/ResetPasswordPage').then((m) => ({ ResetPasswordPage: m.ResetPasswordPage })))
const DashboardPage = lazyNamed(() => import('../pages/DashboardPage').then((m) => ({ DashboardPage: m.DashboardPage })))
const ReportsPage = lazyNamed(() => import('../pages/ReportsPage').then((m) => ({ ReportsPage: m.ReportsPage })))
const AnalyticsPage = lazyNamed(() => import('../pages/AnalyticsPage').then((m) => ({ AnalyticsPage: m.AnalyticsPage })))
const NotFoundPage = lazyNamed(() => import('../pages/NotFoundPage').then((m) => ({ NotFoundPage: m.NotFoundPage })))

const CustomersListPage = lazyNamed(() => import('../pages/customers/CustomersListPage').then((m) => ({ CustomersListPage: m.CustomersListPage })))
const CustomerNewPage = lazyNamed(() => import('../pages/customers/CustomerNewPage').then((m) => ({ CustomerNewPage: m.CustomerNewPage })))
const CustomerDetailPage = lazyNamed(() => import('../pages/customers/CustomerDetailPage').then((m) => ({ CustomerDetailPage: m.CustomerDetailPage })))
const ProductsListPage = lazyNamed(() => import('../pages/products/ProductsListPage').then((m) => ({ ProductsListPage: m.ProductsListPage })))
const ProductNewPage = lazyNamed(() => import('../pages/products/ProductNewPage').then((m) => ({ ProductNewPage: m.ProductNewPage })))
const ProductDetailPage = lazyNamed(() => import('../pages/products/ProductDetailPage').then((m) => ({ ProductDetailPage: m.ProductDetailPage })))
const SuppliersListPage = lazyNamed(() => import('../pages/suppliers/SuppliersListPage').then((m) => ({ SuppliersListPage: m.SuppliersListPage })))
const SupplierNewPage = lazyNamed(() => import('../pages/suppliers/SupplierNewPage').then((m) => ({ SupplierNewPage: m.SupplierNewPage })))
const SupplierDetailPage = lazyNamed(() => import('../pages/suppliers/SupplierDetailPage').then((m) => ({ SupplierDetailPage: m.SupplierDetailPage })))
const AdminDashboardPage = lazyNamed(() => import('../pages/admin/AdminDashboardPage').then((m) => ({ AdminDashboardPage: m.AdminDashboardPage })))
const UsersPage = lazyNamed(() => import('../pages/admin/UsersPage').then((m) => ({ UsersPage: m.UsersPage })))
const RolesPage = lazyNamed(() => import('../pages/admin/RolesPage').then((m) => ({ RolesPage: m.RolesPage })))
const PermissionsPage = lazyNamed(() => import('../pages/admin/PermissionsPage').then((m) => ({ PermissionsPage: m.PermissionsPage })))
const AuditLogsPage = lazyNamed(() => import('../pages/admin/AuditLogsPage').then((m) => ({ AuditLogsPage: m.AuditLogsPage })))
const SettingsPage = lazyNamed(() => import('../pages/admin/SettingsPage').then((m) => ({ SettingsPage: m.SettingsPage })))
const SalesListPage = lazyNamed(() => import('../pages/sales/SalesListPage').then((m) => ({ SalesListPage: m.SalesListPage })))
const SaleNewPage = lazyNamed(() => import('../pages/sales/SaleNewPage').then((m) => ({ SaleNewPage: m.SaleNewPage })))
const SaleDetailPage = lazyNamed(() => import('../pages/sales/SaleDetailPage').then((m) => ({ SaleDetailPage: m.SaleDetailPage })))
const PaymentsListPage = lazyNamed(() => import('../pages/payments/PaymentsListPage').then((m) => ({ PaymentsListPage: m.PaymentsListPage })))
const InventoryListPage = lazyNamed(() => import('../pages/inventory/InventoryListPage').then((m) => ({ InventoryListPage: m.InventoryListPage })))
const PurchasesListPage = lazyNamed(() => import('../pages/purchases/PurchasesListPage').then((m) => ({ PurchasesListPage: m.PurchasesListPage })))
const PurchaseNewPage = lazyNamed(() => import('../pages/purchases/PurchaseNewPage').then((m) => ({ PurchaseNewPage: m.PurchaseNewPage })))
const PurchaseDetailPage = lazyNamed(() => import('../pages/purchases/PurchaseDetailPage').then((m) => ({ PurchaseDetailPage: m.PurchaseDetailPage })))
const ExpensesListPage = lazyNamed(() => import('../pages/expenses/ExpensesListPage').then((m) => ({ ExpensesListPage: m.ExpensesListPage })))

function route(element: ReactElement) {
  return <Suspense fallback={<div className="p-6 text-sm text-ink-500">Loading…</div>}>{element}</Suspense>
}

export const router = createBrowserRouter([
  { path: '/login', element: route(<LoginPage />) },
  { path: '/register', element: route(<RegisterPage />) },
  { path: '/forgot-password', element: route(<ForgotPasswordPage />) },
  { path: '/reset-password/:uid/:token', element: route(<ResetPasswordPage />) },
  { path: '/', element: <Navigate to="/dashboard" replace /> },
  {
    element: <ProtectedRoute />,
    children: [{
      element: <AppLayout />,
      children: [
        { path: '/dashboard', element: route(<DashboardPage />) },
        { path: '/customers', element: route(<CustomersListPage />) },
        { path: '/customers/new', element: route(<CustomerNewPage />) },
        { path: '/customers/:id', element: route(<CustomerDetailPage />) },
        { path: '/products', element: route(<ProductsListPage />) },
        { path: '/products/new', element: route(<ProductNewPage />) },
        { path: '/products/:id', element: route(<ProductDetailPage />) },
        { path: '/suppliers', element: route(<SuppliersListPage />) },
        { path: '/suppliers/new', element: route(<SupplierNewPage />) },
        { path: '/suppliers/:id', element: route(<SupplierDetailPage />) },
        { path: '/sales', element: route(<SalesListPage />) },
        { path: '/sales/new', element: route(<SaleNewPage />) },
        { path: '/sales/:id', element: route(<SaleDetailPage />) },
        { path: '/payments', element: route(<PaymentsListPage />) },
        { path: '/inventory', element: route(<InventoryListPage />) },
        { path: '/purchases', element: route(<PurchasesListPage />) },
        { path: '/purchases/new', element: route(<PurchaseNewPage />) },
        { path: '/purchases/:id', element: route(<PurchaseDetailPage />) },
        { path: '/expenses', element: route(<ExpensesListPage />) },
        { path: '/reports', element: route(<ReportsPage />) },
        { path: '/analytics', element: route(<AnalyticsPage />) },
        { path: '/admin', element: route(<AdminDashboardPage />) },
        { path: '/admin/users', element: route(<UsersPage />) },
        { path: '/admin/roles', element: route(<RolesPage />) },
        { path: '/admin/permissions', element: route(<PermissionsPage />) },
        { path: '/admin/audit-logs', element: route(<AuditLogsPage />) },
        { path: '/admin/settings', element: route(<SettingsPage />) },
      ],
    }],
  },
  { path: '*', element: route(<NotFoundPage />) },
])
