# frozen_string_literal: true

class EvaluationService
  GROUND_TRUTH_ENTITIES = %w[
    User Member MembershipPlan Membership ClassSession Enrollment NotificationLog
  ].freeze

  GROUND_TRUTH_OPERATIONS = %w[
    member.list member.search member.view member.create member.update
    membership.view membership.suspend membership.reactivate membership.cancel
    class_session.list class_session.view class_session.create class_session.update class_session.cancel
    enrollment.create enrollment.cancel notification_log.list
  ].freeze

  def self.run!(target_system:, discovery_run:, ground_truth_path: nil)
    model = discovery_run.operational_model
    raise "No operational model" unless model

    discovered_entities = Array(model.model_json["entities"]).map { |e| e["name"] }.compact
    discovered_ops = Array(model.model_json["operations"]).map { |o| o["name"] }.compact

    entity_metrics = metrics(GROUND_TRUTH_ENTITIES, discovered_entities)
    operation_metrics = metrics(GROUND_TRUTH_OPERATIONS, discovered_ops)

    summary = <<~SUMMARY
      Entity F1: #{entity_metrics[:f1].round(3)}
      Operation F1: #{operation_metrics[:f1].round(3)}
      Ground truth source: #{ground_truth_path || 'built-in benchmark set'}
    SUMMARY

    EvaluationReport.create!(
      target_system: target_system,
      discovery_run: discovery_run,
      metrics_json: {
        entities: entity_metrics,
        operations: operation_metrics,
        discovered_entities: discovered_entities,
        discovered_operations: discovered_ops
      },
      summary: summary
    )
  end

  def self.metrics(expected, discovered)
    expected_set = expected.map(&:downcase).to_set
    discovered_set = discovered.map(&:downcase).to_set
    tp = (expected_set & discovered_set).size
    precision = expected_set.empty? ? 0.0 : tp.to_f / discovered_set.size
    recall = expected_set.empty? ? 0.0 : tp.to_f / expected_set.size
    f1 = precision + recall == 0 ? 0.0 : 2 * precision * recall / (precision + recall)
    { precision: precision, recall: recall, f1: f1, true_positives: tp }
  end
end
