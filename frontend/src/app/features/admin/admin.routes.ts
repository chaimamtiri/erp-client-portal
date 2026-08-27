import { Routes } from '@angular/router';
import { AdminUsersComponent } from './admin-users.component';
import { AdminProductsComponent } from './admin-products.component';
import { AdminOrdersComponent } from './admin-orders.component';

export const ADMIN_ROUTES: Routes = [
  { path: '', redirectTo: 'users', pathMatch: 'full' },
  { path: 'users', component: AdminUsersComponent },
  { path: 'products', component: AdminProductsComponent },
  { path: 'orders', component: AdminOrdersComponent }
];
