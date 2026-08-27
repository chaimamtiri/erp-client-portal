import {
  ChangeDetectionStrategy,
  ChangeDetectorRef,
  Component,
  effect,
  inject
} from '@angular/core';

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

  imports: [
    MatCardModule,
    MatButtonModule,
    MatSelectModule,
    MatFormFieldModule,
    MatInputModule,
    MatIconModule,
    BreadcrumbComponent,
    TranslatePipe
  ],

  templateUrl: './products.component.html',

  styleUrl: './products.component.css',

  changeDetection: ChangeDetectionStrategy.OnPush
})
export class ProductsComponent {

  private readonly productsService =
    inject(ProductsService);

  private readonly cartService =
    inject(CartService);

  private readonly router =
    inject(Router);

  private readonly cdr =
    inject(ChangeDetectorRef);


  protected productList: any[] = [];

  private allProducts: any[] = [];


  protected sortField: string = '';

  protected sortDirection:
    'asc' | 'desc' = 'asc';


  private currentSearchTerm: string = '';

  private currentCategory: string = '';


  constructor() {

    /*
     * ProductsService owns the real backend data.
     *
     * Whenever the signal changes, refresh the shop list.
     *
     * IMPORTANT: this effect runs outside of any DOM event on this
     * component (e.g. triggered by an async HTTP response, or by
     * another component calling ProductsService.refresh()). Under
     * OnPush change detection, Angular has no way to know the view
     * needs to be re-checked unless we explicitly ask it to via
     * markForCheck(). Without this, the shop can silently sit on
     * stale/empty data until something unrelated (like a language
     * change) happens to trigger change detection elsewhere.
     */
    effect(() => {

      const products =
        this.productsService.products();

      /*
       * Extra frontend protection:
       *
       * A normal product must have stock > 0.
       *
       * A service can remain visible with stock 0.
       */
      this.allProducts =
        products.filter(
          product =>
            product.est_bloque !== true &&
            product.est_supprime !== true &&
            (
              product.est_service === true ||
              (product.stock_disponible ?? 0) > 0
            )
        );

      this.applyFilters();

      this.cdr.markForCheck();
    });


    /*
     * Refresh every time the shop component is created.
     *
     * This is important after an order because stock may have
     * changed since the previous visit.
     */
    this.productsService.loadProducts();
  }


  protected get hasError() {
    return this.productsService.hasError();
  }


  onSearch(event: Event): void {

    const input =
      event.target as HTMLInputElement;

    const searchTerm =
      input.value
        .toLowerCase()
        .trim();

    this.currentSearchTerm =
      searchTerm;

    this.applyFilters();
  }


  onFilterCategory(category: string): void {

    this.currentCategory =
      category;

    this.applyFilters();
  }


  private applyFilters(): void {

    let filtered =
      [...this.allProducts];


    /*
     * Search
     */
    if (this.currentSearchTerm) {

      filtered =
        filtered.filter(product =>

          product.name
            ?.toLowerCase()
            .includes(this.currentSearchTerm)

          ||

          product.category
            ?.toLowerCase()
            .includes(this.currentSearchTerm)

          ||

          product.nom
            ?.toLowerCase()
            .includes(this.currentSearchTerm)

          ||

          product.reference
            ?.toLowerCase()
            .includes(this.currentSearchTerm)
        );
    }


    /*
     * Category
     */
    if (this.currentCategory) {

      filtered =
        filtered.filter(product =>

          product.category
            ?.toLowerCase()
            ===
          this.currentCategory
            .toLowerCase()
        );
    }


    this.productList =
      filtered;

    this.applySort();
  }


  sortByPrice(): void {

    this.sortField = 'price';

    this.sortDirection =
      this.sortDirection === 'asc'
        ? 'desc'
        : 'asc';

    this.applySort();
  }


  sortByName(): void {

    this.sortField = 'name';

    this.sortDirection =
      this.sortDirection === 'asc'
        ? 'desc'
        : 'asc';

    this.applySort();
  }


  sortByRating(): void {

    this.sortField = 'rating';

    this.sortDirection =
      this.sortDirection === 'asc'
        ? 'desc'
        : 'asc';

    this.applySort();
  }


  private applySort(): void {

    if (!this.sortField) {
      return;
    }


    const sorted =
      [...this.productList];


    sorted.sort((a, b) => {

      let comparison = 0;


      switch (this.sortField) {

        case 'price':

          comparison =
            (a.prix_vente_ht || 0)
            -
            (b.prix_vente_ht || 0);

          break;


        case 'name':

          comparison =
            (a.nom || '')
              .localeCompare(
                b.nom || ''
              );

          break;


        case 'rating':

          comparison =
            (a.rating || 0)
            -
            (b.rating || 0);

          break;
      }


      return this.sortDirection === 'asc'
        ? comparison
        : -comparison;
    });


    this.productList =
      sorted;
  }


  resetFilters(): void {

    this.currentSearchTerm = '';

    this.currentCategory = '';

    this.sortField = '';

    this.sortDirection = 'asc';

    this.productList =
      [...this.allProducts];
  }


  viewProductDetails(product: any): void {

    /*
     * Keep the existing behavior for now.
     *
     * We can connect this to the product-detail page later.
     */
    console.log(
      'View product details:',
      product
    );
  }


  addToCart(product: any): void {

    /*
     * Never allow a zero-stock normal product
     * to enter the cart.
     */
    if (
      product.est_service !== true &&
      (product.stock_disponible ?? 0) <= 0
    ) {
      return;
    }


    this.cartService.addToCart(
      product
    );
  }
}
