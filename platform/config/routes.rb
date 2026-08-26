Rails.application.routes.draw do
  mount ActionCable.server => "/cable"

  get "up" => "rails/health#show", as: :rails_health_check

  resource :session, only: %i[new create destroy]
  resource :registration, only: %i[new create]
  resource :dashboard, only: :show, controller: "dashboard"

  resources :target_systems, path: "targets", param: :slug, only: %i[new create show edit update destroy] do
    member do
      post :verify_dns
      get :download_access_report
      get :download_postman
      get :discovery_status
      get :api_access_logs
    end
    resources :discovery_runs, only: :create
    resources :api_keys, only: %i[create destroy]
  end

  namespace :internal do
    resources :targets, only: %i[index show], param: :slug
    post "targets/:slug/evaluate", to: "evaluations#create", as: :evaluate_target
  end

  root "dashboard#show"
end
