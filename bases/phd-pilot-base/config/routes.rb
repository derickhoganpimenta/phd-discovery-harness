Rails.application.routes.draw do
  get "up" => "rails/health#show", as: :rails_health_check

  resource :session, only: [ :new, :create, :destroy ]
  resource :dashboard, only: [ :show ], controller: "dashboard"
  resource :profile, only: [ :show ], controller: "profiles"

  resources :members do
    resources :enrollments, only: [ :new, :create ]
  end

  resources :memberships, only: [ :index, :show, :new, :create ] do
    member do
      get :suspend
      patch :suspend, action: :update_suspend
      patch :reactivate
      get :cancel
      patch :cancel, action: :update_cancel
    end
  end

  resources :class_sessions do
    resources :enrollments, only: [ :new, :create ]
    member do
      get :cancel
      patch :cancel, action: :update_cancel
      patch :complete
    end
  end

  resources :enrollments, only: [ :destroy ]
  resources :notification_logs, only: [ :index, :show ]
  resources :users, only: [ :index, :show ]

  root "dashboard#show"
end
