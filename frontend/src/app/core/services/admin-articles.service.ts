
import { Injectable, computed, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { CrudBaseService } from './crud-base.service';
import { Article } from './api-config.service';
import { environment } from '../../../environments/environment';
import { ProductsService } from './products.service';

@Injectable({
  providedIn: 'root'
})
export class AdminArticlesService extends CrudBaseService<Article> {
  protected override endpoint = 'articles';

  private readonly http2 = inject(HttpClient);
  private readonly productsService = inject(ProductsService);

  private readonly articlesData = signal<Article[]>([]);
  private readonly loadingState = signal(false);

  readonly articles = computed(() => this.articlesData());
  readonly isLoading = computed(() => this.loadingState());

  loadArticles(includeInactive = true): void {
  this.loadingState.set(true);

  const params: Record<string, string> = includeInactive
    ? { active: 'false' }
    : { active: 'true' };

  this.getAll(params).subscribe({
    next: (data) => {
      this.articlesData.set(data);
      this.loadingState.set(false);
    },

    error: (err) => {
      console.error('Failed to load articles', err);
      this.loadingState.set(false);
    }
  });
}

  createArticle(payload: Partial<Article>) {
    return this.create(payload);
  }

  updateArticle(id: number, payload: Partial<Article>) {
    return this.update(id, payload);
  }

  deleteArticle(id: number) {
    return this.delete(id);
  }

  uploadImage(file: File) {
    const formData = new FormData();
    formData.append('file', file);

    return this.http2.post<{ url: string }>(
      `${environment.apiUrl}/articles/upload-image`,
      formData
    );
  }

  /**
   * Refresh the shop after an admin changes an article.
   *
   * The admin list and shop list are separate signals.
   * This keeps both synchronized without requiring a page refresh.
   */
  refreshShop(): void {
    this.productsService.refresh();
  }
}
