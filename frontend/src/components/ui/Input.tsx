/**
 * Reusable Input component with validation states and icons.
 * Supports different types, sizes, and validation feedback.
 */

import React, { InputHTMLAttributes, forwardRef } from 'react';
import { clsx } from 'clsx';
import { AlertCircle, CheckCircle2 } from 'lucide-react';

export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  success?: string;
  helperText?: string;
  leftIcon?: React.ReactNode;
  rightIcon?: React.ReactNode;
  fullWidth?: boolean;
  variant?: 'default' | 'filled';
}

const Input = forwardRef<HTMLInputElement, InputProps>(
  (
    {
      className,
      label,
      error,
      success,
      helperText,
      leftIcon,
      rightIcon,
      fullWidth = true,
      variant = 'default',
      id,
      ...props
    },
    ref
  ) => {
    const inputId = id || `input-${Math.random().toString(36).substr(2, 9)}`;

    const baseClasses =
      'block px-3 py-2 text-sm border rounded-md shadow-sm transition-colors duration-200 focus:outline-none focus:ring-2 focus:ring-offset-0 disabled:opacity-50 disabled:cursor-not-allowed';

    const variantClasses = {
      default: 'bg-white',
      filled: 'bg-secondary-50',
    };

    const stateClasses = error
      ? 'border-error-300 text-error-900 placeholder-error-400 focus:border-error-500 focus:ring-error-500'
      : success
      ? 'border-success-300 text-success-900 placeholder-success-400 focus:border-success-500 focus:ring-success-500'
      : 'border-secondary-300 text-secondary-900 placeholder-secondary-400 focus:border-primary-500 focus:ring-primary-500';

    const widthClasses = fullWidth ? 'w-full' : '';

    const hasLeftIcon = leftIcon || error || success;
    const hasRightIcon = rightIcon || error || success;

    const paddingClasses = clsx({
      'pl-10': hasLeftIcon,
      'pr-10': hasRightIcon,
    });

    return (
      <div className={fullWidth ? 'w-full' : ''}>
        {label && (
          <label
            htmlFor={inputId}
            className="block text-sm font-medium text-secondary-700 mb-1"
          >
            {label}
          </label>
        )}

        <div className="relative">
          {/* Left Icon */}
          {(leftIcon || error || success) && (
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              {error ? (
                <AlertCircle className="h-5 w-5 text-error-400" />
              ) : success ? (
                <CheckCircle2 className="h-5 w-5 text-success-400" />
              ) : (
                leftIcon
              )}
            </div>
          )}

          <input
            ref={ref}
            id={inputId}
            className={clsx(
              baseClasses,
              variantClasses[variant],
              stateClasses,
              widthClasses,
              paddingClasses,
              className
            )}
            {...props}
          />

          {/* Right Icon */}
          {rightIcon && (
            <div className="absolute inset-y-0 right-0 pr-3 flex items-center pointer-events-none">
              {rightIcon}
            </div>
          )}
        </div>

        {/* Helper Text / Error / Success Message */}
        {(error || success || helperText) && (
          <p
            className={clsx('mt-1 text-xs', {
              'text-error-600': error,
              'text-success-600': success,
              'text-secondary-500': helperText && !error && !success,
            })}
          >
            {error || success || helperText}
          </p>
        )}
      </div>
    );
  }
);

Input.displayName = 'Input';

export default Input;