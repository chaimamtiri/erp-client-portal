// Composant de la liste des produits - Finalisation Task #14
import { ChangeDetectionStrategy, Component, effect, inject } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatSelectModule } from '@angular/material/select';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { Router } from '@angular/router';
import { BreadcrumbComponent } from '../../ui/breadcrumb/breadcrumb.component';
import { CartService } from '../../core/services/cart.service';
import { ProductsService } from '../../core/services/products.service';
import { TranslatePipe } from '@ngx-translate/core';

@Component({
  selector: 'app-products',
  imports: [MatCardModule, MatButtonModule, MatSelectModule, MatFormFieldModule, MatInputModule, MatIconModule, BreadcrumbComponent, TranslatePipe],
  templateUrl: './products.component.html',
  styleUrl: './products.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class ProductsComponent {
  private readonly productsService = inject(ProductsService);
  private cartService: CartService = inject(CartService);
  private router: Router = inject(Router);

  // Real data from the backend (/api/v1/articles), loaded by ProductsService.
  protected productList: any[] = [];
  private allProducts: any[] = [];

  protected sortField: string = '';
  protected sortDirection: 'asc' | 'desc' = 'asc';
  private currentSearchTerm: string = '';
  private currentCategory: string = '';

  constructor() {
    // productsService.products is a signal — re-sync our local arrays whenever
    // it updates (initial load, or a future loadProducts() refresh call).
    effect(() => {
      const products = this.productsService.products();
      this.allProducts = products;
      this.applyFilters();
    });

    // FIX: this component is recreated on every navigation to /commerce/products,
    // but ProductsService (providedIn: 'root') only auto-loaded once, at app
    // startup. Without this explicit call, any product created/edited/deleted
    // after that first load never appears here until a full page reload.
    this.productsService.loadProducts();
  }

  protected get hasError() {
    return this.productsService.hasError();
  }

  onSearch(event: any) {
    const searchTerm = event.target.value.toLowerCase().trim();
    this.currentSearchTerm = searchTerm;
    this.applyFilters();
  }

  onFilterCategory(category: string) {
    this.currentCategory = category;
    this.applyFilters();
  }

  private applyFilters() {
    let filtered = [...this.allProducts];

    if (this.currentSearchTerm) {
      filtered = filtered.filter(product =>
        product.name?.toLowerCase().includes(this.currentSearchTerm) ||
        product.category?.toLowerCase().includes(this.currentSearchTerm) ||
        product.nom?.toLowerCase().includes(this.currentSearchTerm)
      );
    }

    if (this.currentCategory) {
      filtered = filtered.filter(product =>
        product.category?.toLowerCase() === this.currentCategory.toLowerCase()
      );
    }

    this.productList = filtered;
    this.applySort();
  }

  sortByPrice() {
    this.sortField = 'price';
    this.sortDirection = this.sortDirection === 'asc' ? 'desc' : 'asc';
    this.applySort();
  }

  sortByName() {
    this.sortField = 'name';
    this.sortDirection = this.sortDirection === 'asc' ? 'desc' : 'asc';
    this.applySort();
  }

  sortByRating() {
    this.sortField = 'rating';
    this.sortDirection = this.sortDirection === 'asc' ? 'desc' : 'asc';
    this.applySort();
  }

  private applySort() {
    if (!this.sortField) return;

    const sorted = [...this.productList];
    sorted.sort((a, b) => {
      let comparison = 0;
      switch (this.sortField) {
        case 'price':
          comparison = (a.prix_vente_ht || 0) - (b.prix_vente_ht || 0);
          break;
        case 'name':
          comparison = (a.nom || '').localeCompare(b.nom || '');
          break;
        case 'rating':
          comparison = (a.rating || 0) - (b.rating || 0);
          break;
      }
      return this.sortDirection === 'asc' ? comparison : -comparison;
    });
    this.productList = sorted;
  }

  resetFilters() {
    this.currentSearchTerm = '';
    this.currentCategory = '';
    this.sortField = '';
    this.sortDirection = 'asc';
    this.productList = [...this.allProducts];
  }

  viewProductDetails(product: any): void {
    console.log('View product details:', product);
  }

  addToCart(product: any): void {
    this.cartService.addToCart(product);
  }
}
