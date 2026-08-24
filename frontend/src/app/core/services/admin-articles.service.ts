import { Injectable, computed, inject, signal } from '@angular/core';
import { CrudBaseService } from './crud-base.service';
import { Article } from './api-config.service';

@Injectable({ providedIn: 'root' })
export class AdminArticlesService extends CrudBaseService<Article> {
  protected override endpoint = 'articles';

  private readonly articlesData = signal<Article[]>([]);
  private readonly loadingState = signal(false);

  readonly articles = computed(() => this.articlesData());
  readonly isLoading = computed(() => this.loadingState());

  // includeInactive = true  -> admin wants EVERYTHING (active + blocked), so
  //                            no 'active' filter is sent at all.
  // includeInactive = false -> admin wants ONLY active items, so active=true.
  //
  // FIX: previously this sent active:'false' when includeInactive was true,
  // which told the backend to return only inactive articles instead of all
  // of them — the opposite of what "includeInactive" should mean.
  loadArticles(includeInactive = true): void {
    this.loadingState.set(true);
    const params: Record<string, string> = includeInactive ? {} : { active: 'true' };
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
}
