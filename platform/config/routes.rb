Rails.application.routes.draw do
  mount ActionCable.server => "/cable"

  get "up" => "rails/health#show", as: :rails_health_check

  resource :session, only: %i[new create destroy]
  resource :registration, only: %i[new create]
  resource :dashboard, only: :show, controller: "dashboard"
  namespace :settings do
    resource :agent, only: %i[show update], controller: "agent" do
      post :test_llm
    end
  end

  resources :evaluations, only: :create

  resources :target_systems, path: "targets", param: :slug, only: %i[new create show edit update destroy] do
    resources :evaluation_reports, only: %i[index show create]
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
    get "discovery_runs/:id/config", to: "discovery_configs#show", as: :discovery_run_config
    post "targets/:slug/evaluate", to: "evaluations#create", as: :evaluate_target
  end

  root "dashboard#show"
end
