# frozen_string_literal: true

class TargetSystemsController < ApplicationController
  before_action :require_login
  before_action :set_target, only: %i[show edit update destroy verify_dns download_access_report download_postman discovery_status api_access_logs]

  def new
    @target = TargetSystem.new(browser_channel: :chromium)
  end

  def create
    @target = TargetSystem.new(target_params)
    @target.owner = current_user

    if @target.save
      redirect_to @target, notice: "Target system registered."
    else
      render :new, status: :unprocessable_entity
    end
  end

  def show
    @run = @target.latest_discovery_run
    @access_report = @run&.discovery_access_report
    @logs = @run&.discovery_run_logs&.order(created_at: :asc) || []
    @generated_api = @target.active_generated_api
    @api_access_logs = @generated_api ? ApiAccessLogBuffer.fetch(@target.slug) : []
  end

  def edit
  end

  def update
    if @target.update(update_params)
      redirect_to @target, notice: "Target updated."
    else
      render :edit, status: :unprocessable_entity
    end
  end

  def destroy
    slug = @target.slug
    @target.destroy!
    KafkaProducer.reload_gateway!(slug)
    redirect_to dashboard_path, notice: "Target \"#{slug}\" was removed."
  rescue Kafka::Error => e
    Rails.logger.warn("[TargetSystemsController] gateway reload failed: #{e.message}")
    redirect_to dashboard_path, notice: "Target \"#{slug}\" was removed."
  end

  def verify_dns
    if DnsVerifier.verify!(@target)
      redirect_to @target, notice: "DNS verification succeeded."
    else
      redirect_to @target, alert: "DNS verification failed. Check TXT record and try again."
    end
  end

  def download_access_report
    run = @target.latest_discovery_run
    report = run&.discovery_access_report
    return redirect_to(@target, alert: "No access report.") unless report

    send_data report.remediation_steps,
              filename: "access-report-#{@target.slug}.txt",
              type: "text/plain"
  end

  def download_postman
    collection = @target.postman_collection
    return redirect_to(@target, alert: "No generated API yet.") unless collection

    send_data JSON.pretty_generate(collection),
              filename: "postman-#{@target.slug}.json",
              type: "application/json"
  end

  def discovery_status
    @target.reload
    run = @target.latest_discovery_run&.reload
    logs = if run
      scope = run.discovery_run_logs.order(:id)
      scope = scope.where("id > ?", params[:after_id].to_i) if params[:after_id].present?
      scope
    else
      DiscoveryRunLog.none
    end

    render json: {
      run_id: run&.id,
      run_status: run&.status,
      target_status: @target.status,
      active: run&.pending? || run&.running?,
      finished: run&.completed? || run&.failed? || run&.blocked?,
      error_message: run&.error_message,
      started_at: run&.started_at,
      finished_at: run&.finished_at,
      logs: logs.map { |log| serialize_log(log) }
    }
  end

  def api_access_logs
    return head :not_found unless @target.active_generated_api

    logs = ApiAccessLogBuffer.fetch(@target.slug, after_id: params[:after_id].to_i)
    render json: {
      logs: logs.map { |log| serialize_api_access_log(log) }
    }
  end

  private

  def serialize_api_access_log(log)
    {
      id: log["id"],
      level: log["level"],
      event_type: log["event_type"],
      message: log["message"],
      method: log["method"],
      path: log["path"],
      http_status: log["http_status"],
      duration_ms: log["duration_ms"],
      cache_hit: log["cache_hit"],
      session_subject: log["session_subject"],
      platform_key_prefix: log["platform_key_prefix"],
      client_ip: log["client_ip"],
      created_at: log["created_at"]
    }
  end

  def serialize_log(log)
    {
      id: log.id,
      level: log.level,
      event_type: log.event_type,
      message: log.message,
      page_url: log.page_url,
      http_status: log.http_status,
      created_at: log.created_at.iso8601
    }
  end

  def set_target
    @target = TargetSystem.find_by!(slug: params[:slug])
    require_owner!(@target)
  end

  def target_params
    params.require(:target_system).permit(
      :name, :normalized_url, :slug, :target_login_email, :target_login_password, :target_login_url,
      :context_prompt, :access_mode, :require_platform_api_key, :allow_temp_record_probing,
      :api_host_mode, :custom_api_host, :custom_api_path_prefix,
      :browser_channel, :discovery_mode, :llm_inference_enabled, :llm_model_override,
      :max_list_pages_override, :ui_surface_hint, :target_forward_headers_json
    )
  end

  def update_params
    permitted = target_params
    permitted[:target_login_password] = nil if permitted[:target_login_password].blank?
    permitted[:target_login_email] = nil if permitted[:target_login_email].blank?
    permitted[:target_login_url] = nil if permitted[:target_login_url].blank?
    permitted[:discovery_mode] = nil if permitted[:discovery_mode].blank?
    permitted[:llm_model_override] = permitted[:llm_model_override].presence
    permitted[:max_list_pages_override] = permitted[:max_list_pages_override].presence
    permitted
  end
end
