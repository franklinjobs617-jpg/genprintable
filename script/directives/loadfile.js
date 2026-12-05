/**
 * @license
 * Copyright Dan Munro
 * Released under Expat license <https://directory.fsf.org/wiki/License:Expat>
 */

'use strict';

/**
 * @ngdoc directive
 * @name pbnApp.directive:loadFile
 * @description
 * # loadFile
 */
angular.module('pbnApp')
	.directive('loadFile', function () {
		return {
			restrict: 'A',
			scope: {
				imageLoaded: '&',
				imageError: '&'
			},
			link: function (scope, elem) {
				var zone = elem[0];
				var input = zone.querySelector('input[type="file"]');

				function load(file) {
					if (!file) return;
					if (!file.type.startsWith('image/')) {
						scope.$apply(function () {
							scope.imageError({ message: 'Choose an image file such as JPG, PNG or WebP.' });
						});
						return;
					}
					var reader = new FileReader();
					reader.onload = function () {
						scope.$apply(function () {
							scope.imageLoaded({ img: reader.result });
						});
					};
					reader.onerror = function () {
						scope.$apply(function () {
							scope.imageError({ message: 'This file could not be read. Choose it again or try another image.' });
						});
					};
					reader.readAsDataURL(file);
				}

				zone.addEventListener('dragover', function (event) {
					event.preventDefault();
					zone.classList.add('pbn-drop-active');
				});
				zone.addEventListener('dragleave', function () {
					zone.classList.remove('pbn-drop-active');
				});
				zone.addEventListener('drop', function (event) {
					event.preventDefault();
					zone.classList.remove('pbn-drop-active');
					load(event.dataTransfer.files[0]);
				});
				input.addEventListener('change', function () {
					load(input.files[0]);
					input.value = '';
				});
			}
		};
	});
