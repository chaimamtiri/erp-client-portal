import { Injectable, signal } from '@angular/core';
import { CrudBaseService } from './crud-base.service';
import { Article } from './api-config.service';

@Injectable({
  providedIn: 'root'
})
export class ProductsService extends CrudBaseService<Article> {
  protected override endpoint = 'articles';

  private readonly _products = signal<Article[]>([]);
  private readonly _loadError = signal(false);

  readonly products = this._products.asReadonly();
  readonly hasError = this._loadError.asReadonly();

  constructor() {
    super();

    this.loadProducts();
  }

  loadProducts(): void {
    this._loadError.set(false);

    this.getAll().subscribe({
      next: (articles) => {
        /*
         * The backend already filters the shop endpoint.
         *
         * We keep this frontend filter as a second safety layer.
         */
        const availableProducts = articles.filter(
          (article: Article) =>
            article.est_bloque !== true &&
            article.est_supprime !== true &&
            (
              article.est_service === true ||
              (article.stock_disponible ?? 0) > 0
            )
        );

        this._products.set(
          availableProducts
        );
      },

      error: () => {
        this._loadError.set(true);
        this._products.set([]);
      }
    });
  }

  /**
   * Refresh the shop from the backend.
   *
   * Used after an order is successfully placed so that
   * the new stock levels appear immediately.
   */
  refresh(): void {
    this.loadProducts();
  }

  getProductById(
    id: number
  ): Article | undefined {
    return this._products().find(
      (product: Article) =>
        product.id === id
    );
  }

  fetchProductById(id: number) {
    return this.getById(id);
  }
}
