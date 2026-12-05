/**
 * @license
 * Copyright Dan Munro
 * Released under Expat license <https://directory.fsf.org/wiki/License:Expat>
 */

'use strict';

/**
 * @ngdoc directive
 * @name pbnApp.directive:stage
 * @description
 * # stage
 */
angular.module('pbnApp')
    .directive('stage', function () {
        return {
            restrict: 'A',
            link: function (scope, elem) {
                const canvas = elem[0];
                canvas.addEventListener('click', function (event) {
                    if (scope.step !== 'select') return;

                    const rect = canvas.getBoundingClientRect();
                    if (!rect.width || !rect.height || !canvas.width || !canvas.height) return;

                    const xRatio = Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width));
                    const yRatio = Math.max(0, Math.min(1, (event.clientY - rect.top) / rect.height));
                    const x = Math.min(canvas.width - 1, Math.floor(xRatio * canvas.width));
                    const y = Math.min(canvas.height - 1, Math.floor(yRatio * canvas.height));

                    const left = Math.max(0, x - 3);
                    const top = Math.max(0, y - 3);
                    const width = Math.min(canvas.width, x + 4) - left;
                    const height = Math.min(canvas.height, y + 4) - top;
                    const { data } = scope.ctx.getImageData(left, top, width, height);

                    let red = 0;
                    let green = 0;
                    let blue = 0;
                    for (let i = 0; i < data.length; i += 4) {
                        red += data[i];
                        green += data[i + 1];
                        blue += data[i + 2];
                    }
                    const pixelCount = width * height;
                    scope.addColor({
                        x: xRatio * 100,
                        y: yRatio * 100,
                        r: Math.round(red / pixelCount),
                        g: Math.round(green / pixelCount),
                        b: Math.round(blue / pixelCount)
                    });
                    scope.$apply();
                });
            }
        };
    });
